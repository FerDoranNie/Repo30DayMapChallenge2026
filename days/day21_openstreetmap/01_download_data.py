"""
Día 21 — OpenStreetMap
Oasis urbanos: accesibilidad peatonal a parques y áreas verdes en ciudades de México.

01 — Descarga de datos OSM (red peatonal + áreas verdes) por ciudad.

Estrategia:
  * Una sola consulta Overpass por ciudad que devuelve dos bloques con `out geom`:
      1) ways de la red caminable (footway, pedestrian, living_street, residential,
         unclassified, path, steps)
      2) polígonos de áreas verdes: ways y relations (leisure / landuse / natural)
  * Se guarda la respuesta cruda comprimida en data/raw/day21/<slug>.json.gz
  * Los límites municipales se obtienen con Nominatim (osmnx.geocode_to_gdf) y se
    guardan en data/raw/day21/boundaries.gpkg
  * Reintentos con backoff y espejos alternativos de Overpass.

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "day21"
RAW.mkdir(parents=True, exist_ok=True)

UA = "Repo30DayMapChallenge2026/1.0 (Día 21 OpenStreetMap; github.com/FerDoranNie)"

ENDPOINTS = [
    "https://gall.openstreetmap.de/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

# (slug, consulta Nominatim, bbox de respaldo (S, W, N, E))
CITIES = [
    ("cdmx", "Ciudad de México", (19.02, -99.37, 19.60, -98.93)),
    ("guadalajara", "Guadalajara, Jalisco, Mexico", (20.58, -103.45, 20.75, -103.25)),
    ("monterrey", "Monterrey, Nuevo Leon, Mexico", (25.55, -100.45, 25.85, -100.18)),
    ("puebla", "Municipio de Puebla, Mexico", (18.93, -98.32, 19.14, -98.10)),
    ("merida", "Merida, Yucatan, Mexico", (20.88, -89.75, 21.07, -89.53)),
    ("queretaro", "Santiago de Queretaro, Queretaro, Mexico", (20.50, -100.50, 20.68, -100.30)),
    ("leon", "Leon, Guanajuato, Mexico", (21.03, -101.77, 21.22, -101.58)),
    ("tijuana", "Municipio de Tijuana, Mexico", (32.42, -117.12, 32.56, -116.88)),
]

NETWORK_TAGS = "^(footway|pedestrian|living_street|residential|unclassified|path|steps)$"
GREEN_UNION = """
  way["leisure"~"^(park|garden|nature_reserve|playground)$"]({bbox});
  way["landuse"~"^(grass|forest|meadow|recreation_ground|village_green)$"]({bbox});
  way["natural"~"^(wood|scrub)$"]({bbox});
  relation["leisure"~"^(park|garden|nature_reserve)$"]({bbox});
  relation["landuse"~"^(forest|meadow|recreation_ground|village_green)$"]({bbox});
  relation["natural"~"^(wood|scrub)$"]({bbox});
"""


def query_city(bbox: tuple[float, float, float, float]) -> str:
    s, w, n, e = bbox
    bb = f"{s:.5f},{w:.5f},{n:.5f},{e:.5f}"
    return (
        "[out:json][timeout:900];\n"
        f'way["highway"~"{NETWORK_TAGS}"]({bb});\n'
        "out geom;\n"
        "(\n"
        + GREEN_UNION.format(bbox=bb)
        + ");\n"
        "out geom;\n"
    )


def post_overpass(query: str, tries: int = 8) -> dict:
    last_err = None
    for attempt in range(tries):
        ep = ENDPOINTS[attempt % len(ENDPOINTS)]
        t0 = time.time()
        try:
            r = requests.post(ep, data={"data": query}, headers={"User-Agent": UA}, timeout=1200)
            if r.status_code == 200 and r.content.startswith(b"{"):
                print(f"    OK {ep.split('/')[2]} {time.time() - t0:.0f}s {len(r.content) / 1e6:.1f} MB", flush=True)
                return r.json()
            else:
                last_err = f"HTTP {r.status_code} ({ep.split('/')[2]})"
                print(f"    {last_err}", flush=True)
        except Exception as exc:  # noqa: BLE001
            last_err = f"{type(exc).__name__}: {str(exc)[:80]}"
            print(f"    fallo {ep.split('/')[2]}: {last_err}", flush=True)
        time.sleep(15 + 10 * attempt)
    raise RuntimeError(f"Overpass no respondió: {last_err}")


def boundary_from_overpass(name: str, bbox: tuple[float, float, float, float]):
    """Respaldo: límite municipal (admin_level=8) ensamblado desde OSM."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import polygonize, unary_union

    s, w, n, e = bbox
    query = (
        "[out:json][timeout:180];\n"
        f'rel["boundary"="administrative"]["admin_level"="8"]["name"="{name}"]'
        f"({s:.4f},{w:.4f},{n:.4f},{e:.4f});\n"
        "out geom;\n"
    )
    data = post_overpass(query)
    best = None
    for rel in data.get("elements", []):
        outer = [
            LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
            for m in rel.get("members", [])
            if m.get("role") in ("outer", "") and m.get("geometry")
        ]
        if not outer:
            continue
        for poly in polygonize(unary_union(outer)):
            if best is None or poly.area > best.area:
                best = poly
    return best


def get_boundaries() -> None:
    import geopandas as gpd
    import osmnx as ox
    import pandas as pd

    ox.settings.log_console = False
    out = []
    for slug, query, fallback in CITIES:
        gdf = None
        try:
            gdf = ox.geocode_to_gdf(query).to_crs(4326)
        except Exception as exc:  # noqa: BLE001
            print(f"  límite {slug}: Nominatim falló ({exc})", flush=True)
        time.sleep(1.2)  # política de uso de Nominatim

        if gdf is None or gdf.empty:
            print(f"  límite {slug}: se intenta admin_level=8 en Overpass", flush=True)
            name = query.split(",")[0].replace(" de Zaragoza", "")
            poly = boundary_from_overpass(name, fallback)
            if poly is None:
                print(f"  límite {slug}: sin polígono, se usará bbox", flush=True)
                continue
            gdf = gpd.GeoDataFrame({"slug": [slug]}, geometry=[poly], crs=4326)

        gdf = gdf.copy()
        gdf["slug"] = slug
        out.append(gdf[["slug", "geometry"]])
        b = gdf.total_bounds
        print(f"  límite {slug}: {len(gdf)} polígono(s), bbox {tuple(round(v, 3) for v in b)}", flush=True)

    if out:
        bounds = gpd.GeoDataFrame(pd.concat(out, ignore_index=True), geometry="geometry", crs=4326)
        bounds.to_file(RAW / "boundaries.gpkg", driver="GPKG")
        print(f"  guardado {RAW / 'boundaries.gpkg'}", flush=True)


def main() -> None:
    only = sys.argv[1:] or None
    # primero las ciudades pequeñas (consulta rápida) y al final la más grande
    queue = sorted(
        CITIES,
        key=lambda c: (c[2][2] - c[2][0]) * (c[2][3] - c[2][1]),
    )
    for slug, query, fallback in queue:
        if only and slug not in only:
            continue
        dest = RAW / f"{slug}.json.gz"
        if dest.exists() and dest.stat().st_size > 50_000:
            print(f"[skip] {slug} ya descargado ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
            continue
        s, w, n, e = fallback
        print(f"[{slug}] descargando bbox {s},{w},{n},{e} ...", flush=True)
        try:
            data = post_overpass(query_city(fallback))
        except RuntimeError as exc:
            print(f"  !! {slug}: {exc} (se continúa con la siguiente ciudad)", flush=True)
            continue
        with gzip.open(dest, "wt", encoding="utf-8") as fh:
            json.dump(data, fh)
        print(f"  -> {dest.name} ({dest.stat().st_size / 1e6:.1f} MB comprimido)", flush=True)


if __name__ == "__main__":
    if "--boundaries" in sys.argv:
        get_boundaries()
    else:
        main()
