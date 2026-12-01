"""
Descarga de capas OSM para la lámina base del Día 30 (#30DayMapChallenge 2026).
Guarda GeoJSON crudos en data/raw/day30/.
"""
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "day30"
RAW.mkdir(parents=True, exist_ok=True)

BBOX = (19.05, -99.46, 19.78, -98.67)  # sur, oeste, norte, este
BBOX_STR = ",".join(f"{v:.4f}" for v in BBOX)

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

QUERIES = {
    "agua": """
        nwr["natural"="water"]({bb});
        way["waterway"="riverbank"]({bb});
        nwr["landuse"="reservoir"]({bb});
        nwr["natural"="wetland"]({bb});
    """,
    "bosque": """
        nwr["natural"="wood"]({bb});
        nwr["landuse"="forest"]({bb});
    """,
    "rios": """
        way["waterway"="river"]({bb});
    """,
    "curvas_urbanas": """
        nwr["landuse"="residential"]({bb});
        nwr["landuse"="industrial"]({bb});
    """,
}


def overpass(body: str, tries: int = 3) -> dict:
    q = f"[out:json][timeout:300];({body});out geom;"
    last = None
    for ep in ENDPOINTS:
        for k in range(tries):
            try:
                r = requests.post(
                    ep, data={"data": q}, timeout=360,
                    headers={"User-Agent": "Repo30DayMapChallenge2026/1.0 (academic use)"},
                )
                if r.status_code == 200:
                    return r.json()
                last = f"{r.status_code} {r.text[:120]}"
            except Exception as exc:  # noqa: BLE001
                last = repr(exc)
            time.sleep(3 + 4 * k)
    raise RuntimeError(f"Overpass falló: {last}")


def main() -> None:
    for name, body in QUERIES.items():
        out = RAW / f"{name}.json"
        if out.exists() and out.stat().st_size > 100:
            print(f"[skip] {name} ya existe ({out.stat().st_size/1e6:.1f} MB)")
            continue
        print(f"[get ] {name} ...", flush=True)
        data = overpass(body.format(bb=BBOX_STR))
        out.write_text(json.dumps(data), encoding="utf-8")
        print(f"[ok  ] {name}: {len(data.get('elements', []))} elementos, "
              f"{out.stat().st_size/1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
