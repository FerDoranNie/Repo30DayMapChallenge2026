# -*- coding: utf-8 -*-
"""
#30DayMapChallenge 2026 — Día 27: New tool
Paso 3: Explorador nativo en Lonboard (DuckDB -> PyArrow -> H3HexagonLayer / WebGL).

Genera un HTML autocontenido con Lonboard 0.17:
  - data/processed/day27/day27_lonboard_native.html
  - docs/day27/lonboard.html (si pesa < 20 MB, para enlace público desde GitHub Pages)

Autor: Fernando Dorantes Nieto (@FerDoranNie)
Entorno: Anaconda (data_engineering)
"""

from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
import lonboard.layer._h3 as _lb_h3
import numpy as np
from lonboard import H3HexagonLayer, Map
from lonboard.basemap import CartoStyle, MaplibreBasemap

# Workaround para h3-py 4.2.2 en Windows: cells_to_geo() falla con access violation
# al muestrear celdas globales en default_h3_viewport; ya pasamos view_state explícito.
_lb_h3.default_h3_viewport = lambda *args, **kwargs: None

ROOT = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT / "data" / "processed" / "day27"
PARQUET_PATH = PROC_DIR / "gbif_h4_global.parquet"
OUT_HTML = PROC_DIR / "day27_lonboard_native.html"
DOCS_LONBOARD = ROOT / "docs" / "day27" / "lonboard.html"


def compute_epistemic_rgba(
    pct_human: np.ndarray,
    pct_specimen: np.ndarray,
    pct_machine: np.ndarray,
    total_n: np.ndarray,
) -> np.ndarray:
    """
    Mapea cada hexágono H3 a RGBA uint8:
      - Sensores/eDNA dominantes (pct_machine >= 50): violeta #7C3AED
      - Balance Museos (-100) <-> Ciencia Ciudadana (+100):
        burdeos #9B2226 -> crema #EFE6D5 -> azul #0284C7
      - Opacidad modulada suavemente por log10(total_n)
    """
    n = len(total_n)
    rgba = np.zeros((n, 4), dtype=np.uint8)

    denom = pct_human + pct_specimen
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(denom > 0, (pct_human - pct_specimen) / denom, 0.0)
    t = np.clip(t, -1.0, 1.0)

    # Interpolación piecewise: [-1, 0] (#9B2226 -> #EFE6D5) y [0, 1] (#EFE6D5 -> #0284C7)
    c_mus = np.array([155, 34, 38], dtype=float)
    c_mid = np.array([239, 230, 213], dtype=float)
    c_cit = np.array([2, 132, 199], dtype=float)
    c_sen = np.array([124, 58, 237], dtype=float)

    rgb = np.zeros((n, 3), dtype=float)
    neg = t < 0
    pos = ~neg
    w_neg = (t[neg] + 1.0)[:, None]  # 0 en -1, 1 en 0
    w_pos = t[pos][:, None]          # 0 en 0, 1 en +1
    rgb[neg] = c_mus * (1.0 - w_neg) + c_mid * w_neg
    rgb[pos] = c_mid * (1.0 - w_pos) + c_cit * w_pos

    is_sensor = (pct_machine >= 50.0) & (pct_machine >= pct_human) & (pct_machine >= pct_specimen)
    rgb[is_sensor] = c_sen

    alpha = np.clip(115 + 22 * np.log10(np.maximum(total_n, 1)), 120, 235)
    rgba[:, :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[:, 3] = np.round(alpha).astype(np.uint8)
    return rgba


def main() -> None:
    con = duckdb.connect()
    arrow_tbl = con.sql(f"""
        SELECT
            h4_hex,
            macro_region,
            COALESCE(country_name, 'Océanos / Aguas internacionales') AS lugar,
            total_n,
            pct_human,
            pct_specimen,
            pct_machine,
            pct_aves,
            pct_plantae,
            pct_insecta,
            dom_group,
            epistemic_class
        FROM read_parquet('{PARQUET_PATH.as_posix()}')
    """).to_arrow_table()

    pct_h = arrow_tbl["pct_human"].to_numpy(zero_copy_only=False).astype(float)
    pct_s = arrow_tbl["pct_specimen"].to_numpy(zero_copy_only=False).astype(float)
    pct_m = arrow_tbl["pct_machine"].to_numpy(zero_copy_only=False).astype(float)
    tot_n = arrow_tbl["total_n"].to_numpy(zero_copy_only=False).astype(float)

    colors = compute_epistemic_rgba(pct_h, pct_s, pct_m, tot_n)

    layer = H3HexagonLayer(
        table=arrow_tbl,
        get_hexagon=arrow_tbl["h4_hex"],
        get_fill_color=colors,
        stroked=False,
        filled=True,
        extruded=False,
        pickable=True,
        auto_highlight=True,
        high_precision=False,
    )

    basemap = MaplibreBasemap(mode="overlaid", style=CartoStyle.Positron)
    m = Map(
        layers=[layer],
        basemap=basemap,
        view_state={"longitude": -15.0, "latitude": 18.0, "zoom": 1.6, "pitch": 0},
        show_tooltip=True,
        height=760,
    )

    m.to_html(
        OUT_HTML,
        title="Día 27 — GBIF 3,570M en Lonboard (DuckDB + GeoArrow + H3)",
    )
    size_mb = OUT_HTML.stat().st_size / 1e6
    print(f"Lonboard HTML generado: {OUT_HTML} ({size_mb:.2f} MB, {arrow_tbl.num_rows:,} hexágonos)")

    if size_mb < 20.0:
        DOCS_LONBOARD.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(OUT_HTML, DOCS_LONBOARD)
        print(f"Copiado a {DOCS_LONBOARD} (< 20 MB) para enlace público en GitHub Pages.")
    else:
        print(f"Omitida copia a docs/day27/ porque supera 20 MB ({size_mb:.2f} MB).")


if __name__ == "__main__":
    main()
