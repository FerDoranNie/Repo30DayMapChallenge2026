"""
Día 21 — OpenStreetMap
01b — Descarga de vías conectoras (avenidas y calles de servicio).

La red puramente peatonal (footway/residential/path) queda fragmentada en
supermanzanas cuando se omite la jerarquía vial: en OSM las avenidas primarias
son el único enlace entre colonias. Este script descarga esas clases para
coser el grafo antes de calcular la accesibilidad.

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import gzip
import importlib.util
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dl", _here / "01_download_data.py")
dl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dl)

CONNECTOR_TAGS = "^(primary|secondary|tertiary|trunk|service)$"


def main() -> None:
    only = [a for a in sys.argv[1:] if not a.startswith("-")] or None
    for slug, _query, bbox in dl.CITIES:
        if only and slug not in only:
            continue
        if not (dl.RAW / f"{slug}.json.gz").exists():
            print(f"[{slug}] sin red base, se omite", flush=True)
            continue
        dest = dl.RAW / f"{slug}_links.json.gz"
        if dest.exists() and dest.stat().st_size > 10_000:
            print(f"[skip] {slug} conectores ya descargados", flush=True)
            continue
        s, w, n, e = bbox
        bb = f"{s:.5f},{w:.5f},{n:.5f},{e:.5f}"
        query = (
            "[out:json][timeout:600];\n"
            f'way["highway"~"{CONNECTOR_TAGS}"]({bb});\n'
            "out geom;\n"
        )
        print(f"[{slug}] conectores {bb} ...", flush=True)
        try:
            data = dl.post_overpass(query)
        except RuntimeError as exc:
            print(f"  !! {slug}: {exc}", flush=True)
            continue
        with gzip.open(dest, "wt", encoding="utf-8") as fh:
            json.dump(data, fh)
        print(f"  -> {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
