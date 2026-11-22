"""
DÃ­a 25 â€” Is this a map?
Descarga y procesamiento del Modelo Digital de ElevaciÃ³n (Mapzen/AWS Terrain
Tiles, codificaciÃ³n Terrarium) recortado a MÃ©xico y remuestreado a una malla
regular de 0.02Â° (~2.2 km).

Salidas:
    data/raw/day25/tiles/*.png                (teselas crudas, cachÃ©)
    data/processed/day25/mex_elev_grid.npz    (lon, lat y matriz de elevaciÃ³n)
    data/processed/day25/summary.json
"""

import io
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
import geopandas as gpd
from PIL import Image
import rasterio.features
from rasterio.transform import from_origin

RAW_DIR = "data/raw/day25"
TILE_DIR = os.path.join(RAW_DIR, "tiles")
PROC_DIR = "data/processed/day25"

# Ventana geogrÃ¡fica de MÃ©xico (incluye Baja California y la penÃ­nsula de YucatÃ¡n)
LON_MIN, LON_MAX = -118.2, -86.0
LAT_MIN, LAT_MAX = 13.8, 33.4

ZOOM = 8
GRID_RES = 0.01  # grados

TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


def deg2num(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    lat_r = math.radians(lat)
    y = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n
    return int(x), int(y)


def num2lon(x, z):
    return x / (2 ** z) * 360.0 - 180.0


def num2lat(y, z):
    n = math.pi * (1.0 - 2.0 * y / (2 ** z))
    return math.degrees(math.atan(math.sinh(n)))


def download_tile(z, x, y):
    path = os.path.join(TILE_DIR, f"{z}_{x}_{y}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    r = requests.get(TILE_URL.format(z=z, x=x, y=y), timeout=60)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    return path


def terrarium_elevation(path):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    return (a[:, :, 0] * 256.0 + a[:, :, 1] + a[:, :, 2] / 256.0) - 32768.0


def main():
    os.makedirs(TILE_DIR, exist_ok=True)
    os.makedirs(PROC_DIR, exist_ok=True)

    # 1. Rango de teselas que cubre la ventana de MÃ©xico
    tx0, ty0 = deg2num(LAT_MAX, LON_MIN, ZOOM)
    tx1, ty1 = deg2num(LAT_MIN, LON_MAX, ZOOM)
    xs = list(range(tx0, tx1 + 1))
    ys = list(range(ty0, ty1 + 1))
    jobs = [(ZOOM, x, y) for y in ys for x in xs]
    print(f"Teselas a descargar: {len(jobs)} (z{ZOOM}, x {xs[0]}â€“{xs[-1]}, y {ys[0]}â€“{ys[-1]})")

    with ThreadPoolExecutor(max_workers=10) as ex:
        paths = list(ex.map(lambda j: download_tile(*j), jobs))

    # 2. Mosaico de elevaciÃ³n
    tile_px = 256
    mosaic = np.zeros((len(ys) * tile_px, len(xs) * tile_px), dtype=np.float32)
    for (z, x, y), path in zip(jobs, paths):
        elev = terrarium_elevation(path)
        r0 = ys.index(y) * tile_px
        c0 = xs.index(x) * tile_px
        mosaic[r0:r0 + tile_px, c0:c0 + tile_px] = elev

    # Coordenadas de los centros de pÃ­xel del mosaico (Web Mercator -> lon/lat)
    n = 2 ** ZOOM
    lon_edges = np.array([num2lon(xs[0] + c / tile_px, ZOOM) for c in range(mosaic.shape[1] + 1)])
    lat_edges = np.array([num2lat(ys[0] + r / tile_px, ZOOM) for r in range(mosaic.shape[0] + 1)])
    lon_src = (lon_edges[:-1] + lon_edges[1:]) / 2.0
    lat_src = (lat_edges[:-1] + lat_edges[1:]) / 2.0

    # 3. Remuestreo (bilineal) a una malla regular en lat/lon
    lon = np.arange(LON_MIN, LON_MAX + GRID_RES / 2, GRID_RES)
    lat = np.arange(LAT_MIN, LAT_MAX + GRID_RES / 2, GRID_RES)
    lon = lon[(lon >= lon_src.min()) & (lon <= lon_src.max())]
    lat = lat[(lat >= lat_src.min()) & (lat <= lat_src.max())]

    ci = np.interp(lon, lon_src, np.arange(len(lon_src)))
    # lat_src decrece con la fila: se invierte para interpolar en orden ascendente
    ri = np.interp(lat, lat_src[::-1], np.arange(len(lat_src))[::-1])
    c0 = np.floor(ci).astype(int).clip(0, len(lon_src) - 2)
    r0 = np.floor(ri).astype(int).clip(0, len(lat_src) - 2)
    cx, cy = ci - c0, ri - r0

    e00 = mosaic[np.ix_(r0, c0)]
    e01 = mosaic[np.ix_(r0, c0 + 1)]
    e10 = mosaic[np.ix_(r0 + 1, c0)]
    e11 = mosaic[np.ix_(r0 + 1, c0 + 1)]
    wx = cx[None, :]
    wy = cy[:, None]
    grid = (e00 * (1 - wx) * (1 - wy) + e01 * wx * (1 - wy)
            + e10 * (1 - wx) * wy + e11 * wx * wy)

    # 4. MÃ¡scara de MÃ©xico (para que el relieve de EUA/Guatemala no contamine el perfil)
    states = gpd.read_file("data/raw/day01/mexico_states.geojson").to_crs("EPSG:4326")
    transform = from_origin(lon[0] - GRID_RES / 2, lat[-1] + GRID_RES / 2, GRID_RES, GRID_RES)
    mask = rasterio.features.rasterize(
        [(geom, 1) for geom in states.geometry],
        out_shape=grid.shape,
        transform=transform,
        fill=0,
        all_touched=True,
        dtype="uint8",
    ).astype(bool)
    # rasterize devuelve las filas de norte a sur; la malla va de sur a norte
    mask = np.flipud(mask)

    # DilataciÃ³n de 1 pÃ­xel para no perder la lÃ­nea de costa
    padded = np.pad(mask, 1, mode="edge")
    dil = np.zeros_like(mask)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            dil |= padded[1 + dr:1 + dr + mask.shape[0], 1 + dc:1 + dc + mask.shape[1]]
    mask = dil

    elev = np.where(mask, grid, 0.0).astype(np.float32)
    elev[elev < 0] = 0.0

    # 5. Guardar
    np.savez_compressed(
        os.path.join(PROC_DIR, "mex_elev_grid.npz"),
        lon=lon.astype(np.float32),
        lat=lat.astype(np.float32),
        elev=elev,
        mask=mask,
    )

    # 6. Resumen y punto mÃ¡s alto
    ij = np.unravel_index(np.argmax(elev), elev.shape)
    summary = {
        "zoom": ZOOM,
        "tiles": len(jobs),
        "grid_res_deg": GRID_RES,
        "grid_shape": list(elev.shape),
        "lon_range": [float(lon.min()), float(lon.max())],
        "lat_range": [float(lat.min()), float(lat.max())],
        "max_elev_m": float(elev.max()),
        "max_elev_lon": float(lon[ij[1]]),
        "max_elev_lat": float(lat[ij[0]]),
        "mean_elev_m": float(elev[mask].mean()),
        "land_pixels": int(mask.sum()),
    }
    with open(os.path.join(PROC_DIR, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print("Resumen:", json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
