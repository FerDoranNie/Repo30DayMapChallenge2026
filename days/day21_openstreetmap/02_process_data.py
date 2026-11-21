"""
Día 21 — OpenStreetMap
02 — Procesamiento: red peatonal, áreas verdes y accesibilidad caminando.

Para cada ciudad:
  1. Construye un grafo caminable a partir de los `ways` de OSM (nodos deduplicados
     por coordenada, aristas con longitud geodésica).
  2. Reconstruye los polígonos de áreas verdes (ways + relations multipolígono).
  3. Marca como "fuente" los nodos de la red a <= 80 m de cada área verde.
  4. Dijkstra multi-fuente (scipy) -> distancia mínima caminando a la naturaleza.
  5. Tiempo = distancia / 80 m por minuto (4.8 km/h).
  6. Agrega la mediana de tiempo por hexágono H3 (resolución 8, ~0.74 km²).

Salidas en data/processed/day21/:
  <slug>_hexes.csv    hex_id, lat, lon, minutos, nodos
  <slug>_resumen.json métricas de ciudad

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import gzip
import json
import sys
import warnings
from pathlib import Path

import h3
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "day21"
OUT = ROOT / "data" / "processed" / "day21"
OUT.mkdir(parents=True, exist_ok=True)

H3_RES = 8
SNAP_M = 80.0          # radio de conexión entre área verde y red peatonal
WALK_M_PER_MIN = 80.0  # 4.8 km/h
MIN_PARK_M2 = 5000.0  # descarta jardines de bolsillo y camellones < 0.5 ha (criterio OMS)
MAX_PARK_M2 = 10_000_000.0  # excluye reservas naturales y sierras protegidas > 10 km²
MIN_KM_RED = 6.0  # km de red vial por hexágono (~0.74 km²) para considerarlo tejido urbano
EARTH_R = 6_371_008.8

NET_TAGS = {"footway", "pedestrian", "living_street", "residential", "unclassified", "path", "steps"}
# vías conectoras: la jerarquía vial que une colonias y evita que el grafo se fragmente
CONNECT_TAGS = {"primary", "secondary", "tertiary", "trunk", "service"}
GREEN_LEISURE = {"park", "garden", "nature_reserve", "playground"}
GREEN_LANDUSE = {"grass", "forest", "meadow", "recreation_ground", "village_green"}
GREEN_NATURAL = {"wood"}


def is_public(tags: dict) -> bool:
    access = (tags.get("access") or "").lower()
    if access in {"private", "no", "customers"}:
        return False
    if tags.get("leisure") == "golf_course" or tags.get("golf") == "cartpath":
        return False
    return True


def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 2 * EARTH_R * np.arcsin(np.sqrt(a))


def green_class(tags: dict) -> str | None:
    if not is_public(tags):
        return None
    leisure = tags.get("leisure")
    landuse = tags.get("landuse")
    natural = tags.get("natural")
    if leisure in GREEN_LEISURE:
        # las reservas naturales (parques nacionales, sierras protegidas) no son
        # espacio verde urbano: se excluyen del cálculo de accesibilidad
        if leisure == "nature_reserve":
            return None
        return "parque"
    if natural in GREEN_NATURAL:
        return "bosque"
    if landuse in GREEN_LANDUSE:
        # el césped sólo cuenta si es un espacio verde con nombre propio
        if landuse == "grass" and not tags.get("name"):
            return None
        return "bosque" if landuse == "forest" else "parque"
    return None


def relations_to_polygons(rels: list[dict]) -> list[Polygon]:
    """Ensambla multipolígonos OSM (members outer/inner) a partir de `out geom`."""
    polys: list[Polygon] = []
    for rel in rels:
        outer, inner = [], []
        for m in rel.get("members", []):
            geom = m.get("geometry") or []
            if len(geom) < 2:
                continue
            line = LineString([(p["lon"], p["lat"]) for p in geom])
            (inner if m.get("role") == "inner" else outer).append(line)
        if not outer:
            continue
        try:
            merged = unary_union(outer)
            faces = list(polygonize(merged))
            if not faces:
                continue
            shell = unary_union(faces)
            if inner:
                holes = unary_union(list(polygonize(unary_union(inner))) or [])
                if not holes.is_empty:
                    shell = shell.difference(holes)
            geoms = getattr(shell, "geoms", [shell])
            polys.extend([g for g in geoms if isinstance(g, Polygon) and g.area > 0])
        except Exception:  # noqa: BLE001
            continue
    return polys


def build_graph(ways: list[dict]):
    """Devuelve arrays de aristas (i, j, longitud_m) y coordenadas de nodos."""
    key_of: dict[tuple[float, float], int] = {}
    lats: list[float] = []
    lons: list[float] = []
    ei: list[int] = []
    ej: list[int] = []

    for way in ways:
        geom = way.get("geometry") or []
        if len(geom) < 2:
            continue
        idxs = []
        for p in geom:
            key = (round(p["lat"], 7), round(p["lon"], 7))
            nid = key_of.get(key)
            if nid is None:
                nid = len(lats)
                key_of[key] = nid
                lats.append(key[0])
                lons.append(key[1])
            idxs.append(nid)
        for a, b in zip(idxs[:-1], idxs[1:]):
            if a != b:
                ei.append(a)
                ej.append(b)

    lat = np.asarray(lats)
    lon = np.asarray(lons)
    ei = np.asarray(ei)
    ej = np.asarray(ej)
    length = haversine(lat[ei], lon[ei], lat[ej], lon[ej])
    return lat, lon, ei, ej, length


def process(slug: str) -> dict | None:
    src = RAW / f"{slug}.json.gz"
    if not src.exists():
        print(f"[{slug}] sin datos, se omite")
        return None

    with gzip.open(src, "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    elements = data.get("elements", [])

    # conectores viales (avenidas y calles de servicio) para coser el grafo
    links_path = RAW / f"{slug}_links.json.gz"
    if links_path.exists():
        with gzip.open(links_path, "rt", encoding="utf-8") as fh:
            links = json.load(fh)
        elements = elements + links.get("elements", [])
        print(f"[{slug}] conectores viales añadidos: {len(links.get('elements', [])):,}")

    net_ways, green_ways, green_rels = [], [], []
    for el in elements:
        tags = el.get("tags") or {}
        if el["type"] == "way" and (tags.get("highway") in NET_TAGS or tags.get("highway") in CONNECT_TAGS):
            net_ways.append(el)
        elif green_class(tags):
            if el["type"] == "way":
                green_ways.append(el)
            elif el["type"] == "relation":
                green_rels.append(el)

    print(f"[{slug}] ways red={len(net_ways):,} ways verdes={len(green_ways):,} relations verdes={len(green_rels):,}")

    lat, lon, ei, ej, length = build_graph(net_ways)
    n = len(lat)
    print(f"[{slug}] grafo: {n:,} nodos, {len(ei):,} aristas")

    # --- grafo simétrico disperso -------------------------------------------
    rows = np.concatenate([ei, ej])
    cols = np.concatenate([ej, ei])
    vals = np.concatenate([length, length])
    graph = coo_matrix((vals, (rows, cols)), shape=(n, n)).tocsr()

    # --- áreas verdes --------------------------------------------------------
    geoms: list[Polygon] = []
    kinds: list[str] = []
    for w in green_ways:
        g = w.get("geometry") or []
        if len(g) < 4:
            continue
        coords = [(p["lon"], p["lat"]) for p in g]
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        try:
            poly = Polygon(coords)
            if poly.is_valid and poly.area > 0:
                geoms.append(poly)
                kinds.append(green_class(w["tags"]))
        except Exception:  # noqa: BLE001
            continue
    for poly in relations_to_polygons(green_rels):
        if poly.is_valid:
            geoms.append(poly)
    print(f"[{slug}] polígonos verdes brutos: {len(geoms):,}")

    # --- filtro por área real (proyección local equirectangular) -------------
    lon0 = float(np.mean(lon))
    lat0 = float(np.mean(lat))
    mx = 111_320.0 * np.cos(np.radians(lat0))
    my = 110_574.0

    kept = []
    area_verde = 0.0
    for g in geoms:
        ring = np.asarray(g.exterior.coords)
        area = 0.5 * abs(
            np.dot(ring[:, 0] * mx, np.roll(ring[:, 1] * my, 1))
            - np.dot(ring[:, 1] * my, np.roll(ring[:, 0] * mx, 1))
        )
        if MIN_PARK_M2 <= area <= MAX_PARK_M2:
            kept.append(g)
            area_verde += float(area)
    geoms = kept
    print(f"[{slug}] áreas verdes {MIN_PARK_M2/1e4:.1f}–{MAX_PARK_M2/1e6:.0f} ha: {len(geoms):,} ({area_verde/1e6:.1f} km²)")

    if not geoms:
        return None

    # --- nodos fuente: red a <= SNAP_M de un área verde ----------------------
    node_pts = [Point(x, y) for x, y in zip(lon, lat)]
    tree = STRtree(node_pts)
    snap_deg = SNAP_M / 111_320.0
    source_ids: set[int] = set()
    for g in geoms:
        zone = g.buffer(snap_deg)  # área verde + franja de acceso peatonal
        for idx in tree.query(zone, predicate="contains"):
            source_ids.add(int(idx))

    print(f"[{slug}] nodos fuente (acceso a área verde): {len(source_ids):,}")
    if not source_ids:
        return None

    dist = dijkstra(graph, directed=False, indices=np.array(sorted(source_ids)), min_only=True)
    minutos = dist / WALK_M_PER_MIN
    alcanzable = np.isfinite(minutos)
    print(
        f"[{slug}] nodos alcanzados: {alcanzable.sum():,}/{n:,} "
        f"({100 * alcanzable.mean():.0f}%) | mediana {np.nanmedian(minutos[np.isfinite(minutos)]):.1f} min"
    )

    # --- agregación H3 -------------------------------------------------------
    cells = np.array([h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(lat, lon)])
    df = pd.DataFrame({"hex": cells, "min": minutos, "ok": alcanzable})
    agg = (
        df.groupby("hex")
        .agg(minutos=("min", "median"), nodos=("min", "size"), alcanzable=("ok", "mean"))
        .reset_index()
    )

    # densidad de red por hexágono (km de vía por celda de ~0.74 km²)
    mid_lat = (lat[ei] + lat[ej]) / 2
    mid_lon = (lon[ei] + lon[ej]) / 2
    e_hex = np.array([h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(mid_lat, mid_lon)])
    red_km = pd.DataFrame({"hex": e_hex, "km": length / 1000.0}).groupby("hex")["km"].sum()
    agg["km_red"] = agg["hex"].map(red_km).fillna(0.0)

    # celdas con tejido urbano real: red densa y varios nodos
    agg["urbano"] = (agg["nodos"] >= 4) & (agg["km_red"] >= MIN_KM_RED)
    agg["conectado"] = agg["alcanzable"] >= 0.5
    # las celdas sin ruta peatonal a un área verde se consideran desierto verde (tope 20 min)
    agg["minutos"] = agg["minutos"].fillna(20.0).clip(upper=20.0)
    agg["lat"] = [h3.cell_to_latlng(h)[0] for h in agg["hex"]]
    agg["lon"] = [h3.cell_to_latlng(h)[1] for h in agg["hex"]]

    # recorte al límite municipal cuando está disponible
    bpath = RAW / "boundaries.gpkg"
    if bpath.exists():
        bnd = gpd.read_file(bpath)
        row = bnd[bnd["slug"] == slug]
        if len(row):
            from shapely.prepared import prep

            poly = prep(row.geometry.iloc[0])
            dentro = np.array([poly.contains(Point(x, y)) for x, y in zip(agg["lon"], agg["lat"])])
            agg = agg[dentro].reset_index(drop=True)

    agg["ciudad"] = slug

    # mancha urbana: se conserva sólo la aglomeración continua más grande de celdas
    # (evita que fraccionamientos rurales aislados y caminos vecinales diluyan el indicador)
    hexlist = list(agg.loc[agg["urbano"], "hex"])
    visto: set[str] = set()
    clusters: list[list[str]] = []
    hset = set(hexlist)
    for h in hexlist:
        if h in visto:
            continue
        comp, pila = [], [h]
        visto.add(h)
        while pila:
            cur = pila.pop()
            comp.append(cur)
            for nb in h3.grid_disk(cur, 1):
                if nb in hset and nb not in visto:
                    visto.add(nb)
                    pila.append(nb)
        clusters.append(comp)
    if clusters:
        grande = max(clusters, key=len)
        agg.loc[~agg["hex"].isin(grande), "urbano"] = False
        print(f"[{slug}] aglomeraciones urbanas: {len(clusters)}; se conserva la mayor ({len(grande)} celdas)")

    agg.to_csv(OUT / f"{slug}_hexes.csv", index=False)

    urb = agg[agg["urbano"]]
    area_urb = float(len(urb) * 0.737327)
    resumen = {
        "ciudad": slug,
        "nodos_red": int(n),
        "km_red": float(length.sum() / 1000),
        "poligonos_verdes": int(len(geoms)),
        "nodos_fuente": len(source_ids),
        "hexes_urbanos": int(len(urb)),
        "area_urbana_km2": round(area_urb, 1),
        "area_verde_km2": round(area_verde / 1e6, 1),
        "verde_pct_urbano": round(100 * (area_verde / 1e6) / area_urb, 2) if area_urb else 0.0,
        "pct_10min": round(float((urb["minutos"] <= 10).mean() * 100), 1),
        "pct_5min": round(float((urb["minutos"] <= 5).mean() * 100), 1),
        "pct_15min": round(float((urb["minutos"] <= 15).mean() * 100), 1),
        "pct_desierto": round(float((urb["minutos"] > 15).mean() * 100), 1),
        "min_mediana": round(float(urb["minutos"].median()), 1),
    }
    with open(OUT / f"{slug}_resumen.json", "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)
    print(f"[{slug}] resumen: {resumen}")
    return resumen


def main() -> None:
    slugs = sys.argv[1:] or [p.stem.replace(".json", "") for p in RAW.glob("*.json.gz")]
    for slug in slugs:
        try:
            process(slug)
        except Exception as exc:  # noqa: BLE001
            print(f"[{slug}] ERROR: {type(exc).__name__}: {exc}")
    tab = sorted(OUT.glob("*_resumen.json"))
    if tab:
        df = pd.DataFrame([json.loads(p.read_text(encoding="utf-8")) for p in tab])
        df = df.sort_values("pct_10min", ascending=False)
        df.to_csv(OUT / "resumen_ciudades.csv", index=False)
        print("\n" + df.to_string(index=False))


if __name__ == "__main__":
    main()
