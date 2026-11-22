"""
Día 26 — Water
Descarga las capas oficiales de acuíferos de México:

1. Geometrías de los 653 acuíferos (SIGA / CONAGUA, servicio ArcGIS REST).
2. Disponibilidad media anual 2023 de los 286 acuíferos sin disponibilidad
   (SEMARNAT / CONAGUA, Feature Service "Disponibilidad de los acuíferos, 2023").

Salidas:
    data/raw/day26/acuiferos_esri.json               (respuesta cruda de SIGA)
    data/raw/day26/acuiferos_conagua.geojson         (653 polígonos)
    data/raw/day26/acuiferos_2023_semarnat.geojson   (286 acuíferos, DOF 09/11/2023)

Uso:
    python days/day26_water/01_fetch_data.py [--force]
"""

import json
import os
import sys

import geopandas as gpd
import numpy as np
import requests
from shapely.geometry import Polygon
from shapely.ops import unary_union

RAW = "data/raw/day26"
OUT_653 = f"{RAW}/acuiferos_conagua.geojson"
OUT_286 = f"{RAW}/acuiferos_2023_semarnat.geojson"

SIGA = ("https://sigagis.conagua.gob.mx/ArcGIS/rest/services/"
        "gca/conagua/MapServer/0/query")
SEMARNAT = ("https://geomaticasig1.semarnat.gob.mx/arcgis/rest/services/"
            "Hosted/Disponibilidad_acu%C3%ADferos__2023/FeatureServer/0/query")

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/126.0 Safari/537.36"),
    "Referer": "https://sigagis.conagua.gob.mx/gas1/sections/Disponibilidad_Acuiferos.html",
    "Accept": "application/json, text/plain, */*",
}


def session():
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def esri_a_poligono(geom):
    """Convierte los anillos (rings) de Esri JSON a un polígono de Shapely.

    En Esri los anillos exteriores van en sentido horario (área firmada
    negativa) y los huecos en antihorario.
    """
    outers, holes = [], []
    for anillo in geom["rings"]:
        r = np.asarray(anillo, dtype=float)
        x, y = r[:, 0], r[:, 1]
        area = 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])
        (outers if area < 0 else holes).append(Polygon(r))
    if not outers:
        outers, holes = holes, []
    mp = unary_union(outers)
    for h in holes:
        if mp.contains(h.representative_point()):
            mp = mp.difference(h)
    return mp


def descargar_653(s):
    print("· SIGA: descargando 653 acuíferos…")
    params = {
        "where": "1=1", "outFields": "*", "returnGeometry": "true",
        "f": "json", "outSR": 4326, "geometryPrecision": 5,
        "resultRecordCount": 1000,
    }
    r = s.get(SIGA, params=params, timeout=240, verify=False)
    r.raise_for_status()
    d = r.json()
    feats = d.get("features", [])
    if len(feats) != 653:
        raise RuntimeError(f"Se esperaban 653 acuíferos y llegaron {len(feats)}")
    with open(f"{RAW}/acuiferos_esri.json", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)

    rows, geoms = [], []
    for f in feats:
        rows.append(f["attributes"])
        geoms.append(esri_a_poligono(f["geometry"]))
    gdf = gpd.GeoDataFrame(rows, geometry=geoms, crs=4326)
    gdf.to_file(OUT_653, driver="GeoJSON")
    print(f"  guardado {OUT_653} ({len(gdf)} polígonos)")


def descargar_286(s):
    print("· SEMARNAT: descargando disponibilidad 2023 (286 acuíferos)…")
    params = {
        "where": "1=1", "outFields": "*", "returnGeometry": "true",
        "f": "geojson", "outSR": 4326, "resultRecordCount": 2000,
    }
    r = s.get(SEMARNAT, params=params, timeout=180, verify=False)
    r.raise_for_status()
    d = r.json()
    feats = d.get("features", [])
    if len(feats) != 286:
        raise RuntimeError(f"Se esperaban 286 acuíferos y llegaron {len(feats)}")
    with open(OUT_286, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    print(f"  guardado {OUT_286} ({len(feats)} acuíferos)")


def main():
    force = "--force" in sys.argv
    os.makedirs(RAW, exist_ok=True)
    requests.packages.urllib3.disable_warnings()

    if not force and os.path.exists(OUT_653) and os.path.exists(OUT_286):
        print("Los archivos ya existen; usa --force para volver a descargarlos.")
        return

    s = session()
    if force or not os.path.exists(OUT_653):
        descargar_653(s)
    if force or not os.path.exists(OUT_286):
        descargar_286(s)


if __name__ == "__main__":
    main()
