"""
Día 21 — OpenStreetMap
01d — Descarga de límites administrativos (municipios y alcaldías).

Para cada ciudad se descargan las relaciones `boundary=administrative` de nivel
6 dentro de la caja de la ciudad: en México ese nivel corresponde a los
municipios y, en la CDMX, a las alcaldías. También aparecen los municipios
vecinos, que dan contexto metropolitano al mapa.

Salida: data/raw/day21/admin_<slug>.geojson

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import geopandas as gpd

_here = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, _here / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dl = _load("dl", "01_download_data.py")
p2 = _load("p2", "02_process_data.py")

QUERY = """[out:json][timeout:600];
rel["boundary"="administrative"]["admin_level"="6"]({bb});
out geom;
"""


def main() -> None:
    for slug, _q, bbox in dl.CITIES:
        dest = dl.RAW / f"admin_{slug}.geojson"
        if dest.exists() and dest.stat().st_size > 5000:
            print(f"[skip] {slug}: {dest.name} ya existe", flush=True)
            continue
        s, w, n, e = bbox
        bb = f"{s:.4f},{w:.4f},{n:.4f},{e:.4f}"
        print(f"[{slug}] límites administrativos {bb} ...", flush=True)
        try:
            data = dl.post_overpass(QUERY.format(bb=bb), tries=6)
        except RuntimeError as exc:
            print(f"  !! {slug}: {exc}", flush=True)
            continue

        filas = []
        for rel in data.get("elements", []):
            tags = rel.get("tags") or {}
            nombre = tags.get("name") or ""
            nivel = tags.get("admin_level")
            for poly in p2.relations_to_polygons([rel]):
                filas.append({"slug": slug, "nombre": nombre, "nivel": nivel, "geometry": poly})
        if not filas:
            print(f"  !! {slug}: sin polígonos", flush=True)
            continue

        gdf = gpd.GeoDataFrame(filas, geometry="geometry", crs=4326)
        gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]
        # descarta fragmentos minúsculos (islas, exclaves) para no ensuciar el mapa
        area_km2 = gdf.to_crs(6372).area / 1e6
        gdf = gdf[area_km2 >= 0.5]
        gdf.to_file(dest, driver="GeoJSON")
        print(f"  -> {dest.name}: {len(gdf)} polígonos ({', '.join(sorted(set(gdf.nombre))[:6])}...)", flush=True)


if __name__ == "__main__":
    main()
