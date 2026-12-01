"""
Día 30 — Pen & Paper: Si el Metro del mundo pasara por la CDMX
Descarga las redes reales de metro (vías y estaciones) de 11 ciudades
(CDMX + 10 grandes sistemas del mundo) desde OpenStreetMap (Overpass API),
junto con el contorno administrativo de la CDMX.

Guarda la caché cruda en data/raw/day30/metros/.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "raw" / "day30" / "metros"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# 11 ciudades: CDMX (referencia) + 10 grandes metros del mundo
# anchor = (lat, lon) del corazón histórico / nodo central del sistema
# bbox   = (south, west, north, east) en grados WGS84
CITIES = [
    {
        "slug": "cdmx",
        "name": "Ciudad de México",
        "system": "STC Metro CDMX",
        "country": "México",
        "anchor": (19.4326, -99.1332),  # Zócalo
        "anchor_name": "Zócalo",
        "bbox": (19.24, -99.28, 19.60, -98.92),
        "color": "#E65100",
        "official_km": 226.5,
        "official_stations": 195,
        "official_lines": 12,
        "year": 1969,
    },
    {
        "slug": "tokyo",
        "name": "Tokio",
        "system": "Tokyo Metro & Toei Subway",
        "country": "Japón",
        "anchor": (35.6812, 139.7671),  # Tokyo Station
        "anchor_name": "Tokyo Station",
        "bbox": (35.50, 139.50, 35.85, 140.00),
        "color": "#C62828",
        "official_km": 304.1,
        "official_stations": 286,
        "official_lines": 13,
        "year": 1927,
    },
    {
        "slug": "shanghai",
        "name": "Shanghái",
        "system": "Shanghai Metro",
        "country": "China",
        "anchor": (31.2328, 121.4756),  # People's Square
        "anchor_name": "People's Square",
        "bbox": (30.80, 120.95, 31.55, 122.00),
        "color": "#AD1457",
        "official_km": 831.0,
        "official_stations": 508,
        "official_lines": 20,
        "year": 1993,
    },
    {
        "slug": "beijing",
        "name": "Pekín",
        "system": "Beijing Subway",
        "country": "China",
        "anchor": (39.9075, 116.3972),  # Tiananmen
        "anchor_name": "Tiananmen",
        "bbox": (39.55, 115.95, 40.30, 116.85),
        "color": "#6A1B9A",
        "official_km": 836.0,
        "official_stations": 490,
        "official_lines": 27,
        "year": 1969,
    },
    {
        "slug": "seoul",
        "name": "Seúl",
        "system": "Seoul Metropolitan Subway",
        "country": "Corea del Sur",
        "anchor": (37.5547, 126.9707),  # Seoul Station
        "anchor_name": "Seoul Station",
        "bbox": (37.25, 126.55, 37.80, 127.35),
        "color": "#1565C0",
        "official_km": 353.2,
        "official_stations": 337,
        "official_lines": 9,
        "year": 1974,
    },
    {
        "slug": "london",
        "name": "Londres",
        "system": "London Underground",
        "country": "Reino Unido",
        "anchor": (51.5101, -0.1342),  # Piccadilly Circus
        "anchor_name": "Piccadilly Circus",
        "bbox": (51.35, -0.65, 51.75, 0.28),
        "color": "#0D47A1",
        "official_km": 402.0,
        "official_stations": 272,
        "official_lines": 11,
        "year": 1863,
    },
    {
        "slug": "nyc",
        "name": "Nueva York",
        "system": "New York City Subway",
        "country": "Estados Unidos",
        "anchor": (40.7557, -73.9870),  # Times Square
        "anchor_name": "Times Square",
        "bbox": (40.55, -74.12, 40.92, -73.72),
        "color": "#00695C",
        "official_km": 399.0,
        "official_stations": 472,
        "official_lines": 28,
        "year": 1904,
    },
    {
        "slug": "paris",
        "name": "París",
        "system": "Métro de Paris",
        "country": "Francia",
        "anchor": (48.8584, 2.3470),  # Châtelet
        "anchor_name": "Châtelet",
        "bbox": (48.72, 2.18, 48.98, 2.52),
        "color": "#2E7D32",
        "official_km": 245.6,
        "official_stations": 321,
        "official_lines": 16,
        "year": 1900,
    },
    {
        "slug": "madrid",
        "name": "Madrid",
        "system": "Metro de Madrid",
        "country": "España",
        "anchor": (40.4169, -3.7035),  # Sol
        "anchor_name": "Puerta del Sol",
        "bbox": (40.25, -3.92, 40.58, -3.42),
        "color": "#D84315",
        "official_km": 294.0,
        "official_stations": 302,
        "official_lines": 13,
        "year": 1919,
    },
    {
        "slug": "moscow",
        "name": "Moscú",
        "system": "Moscow Metro",
        "country": "Rusia",
        "anchor": (55.7558, 37.6173),  # Kremlin / Okhotny Ryad
        "anchor_name": "Okhotny Ryad",
        "bbox": (55.48, 37.25, 56.00, 38.00),
        "color": "#B71C1C",
        "official_km": 471.0,
        "official_stations": 263,
        "official_lines": 15,
        "year": 1935,
    },
    {
        "slug": "saopaulo",
        "name": "São Paulo",
        "system": "Metrô de São Paulo",
        "country": "Brasil",
        "anchor": (-23.5503, -46.6339),  # Sé
        "anchor_name": "Praça da Sé",
        "bbox": (-23.75, -46.82, -23.42, -46.40),
        "color": "#00838F",
        "official_km": 104.4,
        "official_stations": 91,
        "official_lines": 6,
        "year": 1974,
    },
]


def query_overpass(query: str, timeout_s: int = 55, preferred_idx: int = 0) -> dict:
    last_err = None
    ordered = OVERPASS_ENDPOINTS[preferred_idx:] + OVERPASS_ENDPOINTS[:preferred_idx]
    for attempt in range(3):
        for ep in ordered:
            try:
                r = requests.post(
                    ep,
                    data={"data": query},
                    timeout=timeout_s,
                    headers={"User-Agent": "Repo30DayMapChallenge2026-Day30/1.0"},
                )
                if r.status_code == 200:
                    return r.json()
                last_err = f"{ep} HTTP {r.status_code}: {r.text[:160]}"
            except Exception as exc:
                last_err = f"{ep} {exc}"
            time.sleep(1.0)
        time.sleep(2)
    raise RuntimeError(f"Overpass failed after retries: {last_err}")


def fetch_city(city: dict, idx: int = 0) -> str:
    out_file = OUT_DIR / f"{city['slug']}.json"
    if out_file.exists() and out_file.stat().st_size > 2000:
        return f"  [cache] {city['slug']} ({out_file.stat().st_size // 1024} KB)"

    s, w, n, e = city["bbox"]
    query = f"""
    [out:json][timeout:45];
    (
      way["railway"="subway"]["service"!~"yard|siding|crossover|spur"]({s},{w},{n},{e});
      node["railway"="station"]["station"="subway"]({s},{w},{n},{e});
    );
    out geom qt;
    """
    t0 = time.time()
    data = query_overpass(query, preferred_idx=idx % len(OVERPASS_ENDPOINTS))
    n_el = len(data.get("elements", []))
    out_file.write_text(json.dumps(data), encoding="utf-8")
    return f"  [fetch] {city['name']} ({city['slug']}): OK ({n_el} elements, {out_file.stat().st_size // 1024} KB, {time.time() - t0:.1f}s)"


def fetch_cdmx_boundary() -> None:
    out_file = OUT_DIR / "cdmx_boundary.json"
    if out_file.exists() and out_file.stat().st_size > 2000:
        print(f"  [cache] cdmx_boundary ({out_file.stat().st_size // 1024} KB)")
        return

    query = """
    [out:json][timeout:35];
    (
      relation["wikidata"="Q1489"]["boundary"="administrative"](19.0,-99.4,19.65,-98.9);
    );
    out geom qt;
    """
    print("  [fetch] CDMX boundary...", end=" ", flush=True)
    t0 = time.time()
    data = query_overpass(query)
    out_file.write_text(json.dumps(data), encoding="utf-8")
    print(f"OK ({len(data.get('elements', []))} elements, {time.time() - t0:.1f}s)")


def main() -> None:
    print("Descargando redes de metro desde OpenStreetMap (Overpass API)...")
    fetch_cdmx_boundary()
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(fetch_city, city, i): city for i, city in enumerate(CITIES)}
        for fut in as_completed(futs):
            print(fut.result(), flush=True)
    (OUT_DIR / "cities_meta.json").write_text(
        json.dumps(CITIES, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Descarga completada.")


if __name__ == "__main__":
    main()
