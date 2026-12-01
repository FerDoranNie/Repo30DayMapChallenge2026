"""
Día 30 — Pen & Paper: Si el Metro del mundo pasara por la CDMX
Procesa los JSON de OpenStreetMap de las 11 ciudades, reconstruye líneas y
estaciones, las proyecta en Azimutal Equidistante (1:1 real en metros) centrada
en el corazón histórico de cada red, y prepara el contexto geográfico del
Centro de México en el mismo sistema de coordenadas centrado en el Zócalo.

Salida: data/processed/day30_metros_aeqd.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import pyproj
from shapely.geometry import LineString, MultiLineString, MultiPoint, Polygon
from shapely.ops import linemerge, polygonize, unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "day30" / "metros"
PROC_DIR = ROOT / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

ZOCALO_LAT, ZOCALO_LON = 19.4326, -99.1332
CDMX_AEQD = pyproj.CRS.from_proj4(
    f"+proj=aeqd +lat_0={ZOCALO_LAT} +lon_0={ZOCALO_LON} +datum=WGS84 +units=m +no_defs"
)
WGS84 = pyproj.CRS.from_epsg(4326)
TO_CDMX_AEQD = pyproj.Transformer.from_crs(WGS84, CDMX_AEQD, always_xy=True)

# Referencias geográficas del Valle de México y Altiplano Central
LANDMARKS = [
    {"name": "Zócalo", "lat": 19.4326, "lon": -99.1332, "tier": 1},
    {"name": "Santa Fe", "lat": 19.3660, "lon": -99.2610, "tier": 2},
    {"name": "Xochimilco", "lat": 19.2630, "lon": -99.1040, "tier": 2},
    {"name": "Ecatepec", "lat": 19.6010, "lon": -99.0600, "tier": 2},
    {"name": "Naucalpan", "lat": 19.4780, "lon": -99.2390, "tier": 2},
    {"name": "Texcoco", "lat": 19.5120, "lon": -98.8830, "tier": 2},
    {"name": "AIFA", "lat": 19.7420, "lon": -99.0150, "tier": 2},
    {"name": "Teotihuacán", "lat": 19.6925, "lon": -98.8438, "tier": 2},
    {"name": "Chalco", "lat": 19.2640, "lon": -98.8970, "tier": 2},
    {"name": "Toluca", "lat": 19.2826, "lon": -99.6557, "tier": 1},
    {"name": "Cuernavaca", "lat": 18.9242, "lon": -99.2216, "tier": 1},
    {"name": "Pachuca", "lat": 20.1011, "lon": -98.7591, "tier": 1},
    {"name": "Tula", "lat": 20.0540, "lon": -99.3440, "tier": 2},
    {"name": "Amecameca", "lat": 19.1260, "lon": -98.7650, "tier": 2},
]


def round_coords(coords, ndigits: int = 0):
    if ndigits == 0:
        return [[int(round(x)), int(round(y))] for x, y in coords]
    return [[round(x, ndigits), round(y, ndigits)] for x, y in coords]


def process_city(meta: dict) -> dict:
    raw_path = RAW_DIR / f"{meta['slug']}.json"
    data = json.loads(raw_path.read_text(encoding="utf-8"))
    elements = data.get("elements", [])

    nodes = {}
    ways = []
    stations = []
    for el in elements:
        t = el.get("type")
        if t == "node":
            nodes[el["id"]] = (el["lon"], el["lat"])
            tags = el.get("tags", {})
            if tags.get("railway") == "station" or tags.get("station") == "subway":
                stations.append((el["lon"], el["lat"], tags.get("name", "")))
        elif t == "way":
            ways.append(el)

    anchor_lat, anchor_lon = meta["anchor"]
    city_crs = pyproj.CRS.from_proj4(
        f"+proj=aeqd +lat_0={anchor_lat} +lon_0={anchor_lon} +datum=WGS84 +units=m +no_defs"
    )
    tf = pyproj.Transformer.from_crs(WGS84, city_crs, always_xy=True)

    # Construir líneas proyectadas en metros relativos al centro histórico
    raw_lines = []
    for w in ways:
        if "geometry" in w:
            pts = [(p["lon"], p["lat"]) for p in w["geometry"]]
        else:
            nds = w.get("nodes", [])
            pts = [nodes[nid] for nid in nds if nid in nodes]
        if len(pts) < 2:
            continue
        xs, ys = tf.transform([p[0] for p in pts], [p[1] for p in pts])
        line = LineString(zip(xs, ys))
        # Descartar fragmentos atípicos a más de 85 km del centro
        if line.is_empty or line.length < 5:
            continue
        cx, cy = line.centroid.x, line.centroid.y
        if math.hypot(cx, cy) > 85_000:
            continue
        raw_lines.append(line)

    merged = linemerge(raw_lines) if raw_lines else MultiLineString()
    if isinstance(merged, LineString):
        geoms = [merged]
    elif isinstance(merged, MultiLineString):
        geoms = list(merged.geoms)
    else:
        geoms = raw_lines

    # Simplificar a 90 m para rendimiento web ágil y trazo limpio tipo pluma
    lines_out = []
    all_pts = []
    max_r = 0.0
    min_x, max_x = 1e9, -1e9
    min_y, max_y = 1e9, -1e9

    for g in geoms:
        sg = g.simplify(90.0, preserve_topology=False)
        if sg.is_empty or sg.length < 80:
            continue
        coords = list(sg.coords)
        for x, y in coords:
            r = math.hypot(x, y)
            if r > max_r:
                max_r = r
            if x < min_x:
                min_x = x
            if x > max_x:
                max_x = x
            if y < min_y:
                min_y = y
            if y > max_y:
                max_y = y
        all_pts.extend(coords[::max(1, len(coords) // 4)])
        lines_out.append(round_coords(coords, 0))

    # Estaciones (deduplicadas en rejilla de 180 m para evitar duplicados de andén)
    seen_cells = set()
    stations_out = []
    for lon, lat, name in stations:
        x, y = tf.transform(lon, lat)
        if math.hypot(x, y) > 85_000:
            continue
        cell = (int(round(x / 180.0)), int(round(y / 180.0)))
        if cell in seen_cells:
            continue
        seen_cells.add(cell)
        stations_out.append([int(round(x)), int(round(y))])

    # Área convexa aproximada (km²)
    hull_km2 = 0.0
    if len(all_pts) >= 3:
        hull = MultiPoint(all_pts).convex_hull
        hull_km2 = round(hull.area / 1e6, 1)

    span_ew_km = round((max_x - min_x) / 1000.0, 1) if max_x > min_x else 0.0
    span_ns_km = round((max_y - min_y) / 1000.0, 1) if max_y > min_y else 0.0
    max_radius_km = round(max_r / 1000.0, 1)

    print(
        f"  {meta['name']:18s} | {len(lines_out):4d} segmentos | "
        f"{len(stations_out):3d} est. OSM | radio max {max_radius_km:4.1f} km | "
        f"ext {span_ew_km:4.1f}x{span_ns_km:4.1f} km | área {hull_km2:6.1f} km²"
    )

    return {
        **meta,
        "metrics": {
            "max_radius_km": max_radius_km,
            "span_ew_km": span_ew_km,
            "span_ns_km": span_ns_km,
            "hull_km2": hull_km2,
            "osm_stations": len(stations_out),
            "segments": len(lines_out),
        },
        "lines": lines_out,
        "stations": stations_out,
    }


def extract_cdmx_boundary() -> list:
    raw_path = RAW_DIR / "cdmx_boundary.json"
    data = json.loads(raw_path.read_text(encoding="utf-8"))
    nodes = {}
    ways = {}
    for el in data.get("elements", []):
        if el["type"] == "node":
            nodes[el["id"]] = (el["lon"], el["lat"])
        elif el["type"] == "way":
            ways[el["id"]] = el.get("nodes", [])

    line_geoms = []
    for el in data.get("elements", []):
        if el["type"] == "relation":
            for m in el.get("members", []):
                if m.get("type") == "way" and m.get("role") in ("outer", ""):
                    if "geometry" in m:
                        pts = [(p["lon"], p["lat"]) for p in m["geometry"]]
                    else:
                        nds = ways.get(m["ref"], [])
                        pts = [nodes[n] for n in nds if n in nodes]
                    if len(pts) >= 2:
                        xs, ys = TO_CDMX_AEQD.transform(
                            [p[0] for p in pts], [p[1] for p in pts]
                        )
                        line_geoms.append(LineString(zip(xs, ys)))

    polys = list(polygonize(line_geoms))
    if not polys:
        return []
    merged = unary_union(polys).simplify(250.0, preserve_topology=True)
    out = []
    if isinstance(merged, Polygon):
        out.append(round_coords(list(merged.exterior.coords), 0))
    else:
        for p in merged.geoms:
            if p.area > 5e6:
                out.append(round_coords(list(p.exterior.coords), 0))
    return out


def extract_urban_footprint() -> list:
    gpkg = PROC_DIR / "day30_mancha_urbana.gpkg"
    if not gpkg.exists():
        return []
    gdf = gpd.read_file(gpkg).to_crs(CDMX_AEQD)
    merged = gdf.geometry.unary_union.simplify(300.0, preserve_topology=True)
    out = []
    geoms = [merged] if isinstance(merged, Polygon) else list(merged.geoms)
    for p in geoms:
        if p.area > 4e6:
            out.append(round_coords(list(p.exterior.coords), 0))
    return out


def extract_landmarks() -> list:
    out = []
    for lm in LANDMARKS:
        x, y = TO_CDMX_AEQD.transform(lm["lon"], lm["lat"])
        out.append({
            "name": lm["name"],
            "x": int(round(x)),
            "y": int(round(y)),
            "dist_km": round(math.hypot(x, y) / 1000.0, 1),
            "tier": lm["tier"],
        })
    return out


def main() -> None:
    cities_meta = json.loads((RAW_DIR / "cities_meta.json").read_text(encoding="utf-8"))
    print("Procesando y proyectando 11 redes de metro en Azimutal Equidistante 1:1...")
    cities_proc = [process_city(m) for m in cities_meta]

    cdmx_poly = extract_cdmx_boundary()
    urban_poly = extract_urban_footprint()
    landmarks = extract_landmarks()

    payload = {
        "projection": "Azimuthal Equidistant centered on each city's historic core, aligned 1:1 (meters) to Zócalo CDMX",
        "zocalo": {"lat": ZOCALO_LAT, "lon": ZOCALO_LON},
        "cdmx_boundary": cdmx_poly,
        "urban_footprint": urban_poly,
        "landmarks": landmarks,
        "cities": cities_proc,
    }

    out_path = PROC_DIR / "day30_metros_aeqd.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024.0
    print(f"\nGuardado: {out_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
