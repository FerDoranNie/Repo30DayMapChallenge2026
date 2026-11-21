"""
Día 21 — OpenStreetMap
01c — Descarga de la Ciudad de México por teselas.

Una consulta única (red + áreas verdes + relations) excede la capacidad de
Overpass para la CDMX. Se descarga en cuatro teselas con traslape y, dentro de
cada una, en dos consultas separadas: red peatonal y polígonos verdes.

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import gzip
import importlib.util
import json
from pathlib import Path

_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dl", _here / "01_download_data.py")
dl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dl)

# (S, W, N, E) con traslape de ~0.03° entre teselas; el cuadrante noreste se
# parte en dos porque su consulta excede el tiempo de espera de Overpass
TILES = [
    (19.02, -99.37, 19.33, -99.14),
    (19.02, -99.18, 19.33, -98.93),
    (19.28, -99.37, 19.60, -99.14),
    (19.28, -99.18, 19.44, -98.93),
    (19.42, -99.18, 19.60, -98.93),
]

GREEN_WAYS = """
  way["leisure"~"^(park|garden|nature_reserve|playground)$"]({bb});
  way["landuse"~"^(grass|forest|meadow|recreation_ground|village_green)$"]({bb});
  way["natural"~"^(wood|scrub)$"]({bb});
"""

GREEN_RELS = """
  relation["leisure"~"^(park|garden|nature_reserve)$"]({bb});
"""


def main() -> None:
    dest = dl.RAW / "cdmx.json.gz"
    cache = dl.RAW / "cdmx_tiles"
    cache.mkdir(exist_ok=True)
    merged: dict[tuple[str, int], dict] = {}

    for i, (s, w, n, e) in enumerate(TILES, start=1):
        tile_file = cache / f"tile{i}.json.gz"
        if tile_file.exists() and tile_file.stat().st_size > 10_000:
            with gzip.open(tile_file, "rt", encoding="utf-8") as fh:
                els = json.load(fh)["elements"]
            for el in els:
                merged[(el["type"], el["id"])] = el
            print(f"[cdmx] tesela {i}: recuperada de caché ({len(els):,} elementos)", flush=True)
            continue

        bb = f"{s:.5f},{w:.5f},{n:.5f},{e:.5f}"
        tile: dict[tuple[str, int], dict] = {}
        print(f"[cdmx] tesela {i}/{len(TILES)} red {bb} ...", flush=True)
        try:
            data = dl.post_overpass(
                "[out:json][timeout:900];\n"
                f'way["highway"~"{dl.NETWORK_TAGS}"]({bb});\n'
                "out geom;\n"
            )
            for el in data.get("elements", []):
                tile[(el["type"], el["id"])] = el
        except RuntimeError as exc:
            print(f"  !! red tesela {i}: {exc} (se reintentará en la próxima corrida)", flush=True)
            continue

        print(f"[cdmx] tesela {i}/{len(TILES)} áreas verdes ...", flush=True)
        try:
            green = dl.post_overpass(
                "[out:json][timeout:600];\n(\n"
                + GREEN_WAYS.format(bb=bb)
                + ");\nout geom;\n(\n"
                + GREEN_RELS.format(bb=bb)
                + ");\nout geom;\n"
            )
            for el in green.get("elements", []):
                tile[(el["type"], el["id"])] = el
        except RuntimeError as exc:
            print(f"  !! verde tesela {i}: {exc} (se continúa sin verde)", flush=True)

        with gzip.open(tile_file, "wt", encoding="utf-8") as fh:
            json.dump({"elements": list(tile.values())}, fh)
        merged.update(tile)
        print(f"  tesela {i}: guardada en caché ({len(tile):,} elementos)", flush=True)

    if not merged:
        raise SystemExit("No se pudo descargar ninguna tesela de la CDMX")

    with gzip.open(dest, "wt", encoding="utf-8") as fh:
        json.dump({"elements": list(merged.values())}, fh)
    print(f"[cdmx] -> {dest.name} ({len(merged):,} elementos, {dest.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
