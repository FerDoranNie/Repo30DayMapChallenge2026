# -*- coding: utf-8 -*-
"""
#30DayMapChallenge 2026 — Día 27: New tool
Póster editorial 300 dpi (Estilo Atlas Enmarcado):
"LOS DOS MAPAS DE LA VIDA: Museos, ciencia ciudadana y el sesgo ornitológico
en 3,570 millones de registros de GBIF"

Entradas:
  - data/processed/day27/gbif_h4_global.parquet
  - data/processed/day27/summary_stats.json
  - data/raw/day04/ne_50m_admin_0_countries.geojson

Salidas:
  - outputs/high_res/day27_new_tool_dos_mapas_vida.png (5400 x 3480 px, 300 dpi)
  - outputs/gallery/day27_new_tool_dos_mapas_vida.png  (1800 px de ancho)

Autor: Fernando Dorantes Nieto (@FerDoranNie)
Entorno: Anaconda (data_engineering)
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import duckdb
import h3
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PatchCollection, PolyCollection
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from PIL import Image
from shapely.geometry import box, shape
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from utils.theme_map2026 import apply_map_style, map_caption  # noqa: E402

PROC_DIR = ROOT / "data" / "processed" / "day27"
PARQUET_PATH = PROC_DIR / "gbif_h4_global.parquet"
STATS_PATH = PROC_DIR / "summary_stats.json"
COUNTRIES_GJ = ROOT / "data" / "raw" / "day04" / "ne_50m_admin_0_countries.geojson"

OUT_NAME = "day27_new_tool_dos_mapas_vida.png"
OUT_HIGH = ROOT / "outputs" / "high_res" / OUT_NAME
OUT_GALLERY = ROOT / "outputs" / "gallery" / OUT_NAME
OUT_HIGH.parent.mkdir(parents=True, exist_ok=True)
OUT_GALLERY.parent.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Paleta Estilo Atlas Enmarcado (AGENTS.md)
# ---------------------------------------------------------------------------
PAPER = "#F7F4EB"
CARD = "#FFFDF8"
OCEAN = "#DCE6F2"
LAND_SLATE = "#24344D"
COAST_DARK = "#162235"
FRAME = "#94A3B8"
RULE = "#CBD5E1"
GRAT_BLUE = "#C4D5E8"

INK = "#0F172A"
SUBINK = "#334155"
MUTED = "#475569"
LIGHT_MUTED = "#64748B"

# Colores semánticos
COL_MUSEUM = "#9B2226"    # Burdeos / Terracota profunda (Museos y herbarios)
COL_HYBRID = "#EFE6D5"    # Marfil cálido (Híbrido)
COL_CITIZEN = "#0284C7"   # Azul cerúleo (Ciencia ciudadana)
COL_SENSOR = "#7C3AED"    # Violeta (Sensores y eDNA)

# Paleta aves (Panel B)
COL_BIRD_LOW = "#334155"
COL_BIRD_MID = "#F59E0B"
COL_BIRD_HIGH = "#E11D48"

plt.rcParams.update({
    "font.family": "Georgia",
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": SUBINK,
    "ytick.color": SUBINK,
    "axes.unicode_minus": False,
})

# ---------------------------------------------------------------------------
# Proyección Equal Earth vectorizada
# ---------------------------------------------------------------------------
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M_EQ = math.sqrt(3.0) / 2.0


def eqearth(lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lam = np.radians(np.asarray(lon, dtype=np.float64))
    phi = np.radians(np.asarray(lat, dtype=np.float64))
    theta = np.arcsin(M_EQ * np.sin(phi))
    t2 = theta * theta
    t6 = t2 * t2 * t2
    denom = 3.0 * (A1 + 3.0 * A2 * t2 + t6 * (7.0 * A3 + 9.0 * A4 * t2))
    x = 2.0 * math.sqrt(3.0) * lam * np.cos(theta) / denom
    y = theta * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, y


def build_land_layers() -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Carga Natural Earth 50m partido en el antimeridiano."""
    with open(COUNTRIES_GJ, encoding="utf-8") as fh:
        gj = json.load(fh)

    hemis = [box(-180, -90, 0, 90), box(0, -90, 180, 90)]
    land_patches, coast_segments = [], []

    for ft in gj["features"]:
        if not ft["geometry"]:
            continue
        geom = make_valid(shape(ft["geometry"]))
        for hemi in hemis:
            inter = geom.intersection(hemi)
            if inter.is_empty:
                continue
            parts = [inter] if inter.geom_type == "Polygon" else list(getattr(inter, "geoms", []))
            for part in parts:
                if part.geom_type != "Polygon" or part.area <= 0:
                    continue
                for k, ring in enumerate([part.exterior, *part.interiors]):
                    coords = np.asarray(ring.coords)
                    if len(coords) < 3:
                        continue
                    x, y = eqearth(coords[:, 0], coords[:, 1])
                    xy = np.column_stack([x, y])
                    if k == 0:
                        land_patches.append(xy)
                    coast_segments.append(xy)
    return land_patches, coast_segments


def build_graticule() -> list[np.ndarray]:
    segs = []
    for lon in range(-150, 180, 30):
        lat = np.linspace(-80, 84, 200)
        x, y = eqearth(np.full_like(lat, lon), lat)
        segs.append(np.column_stack([x, y]))
    for lat in [-60, -30, 0, 30, 60]:
        lon = np.linspace(-180, 180, 400)
        x, y = eqearth(lon, np.full_like(lon, lat))
        segs.append(np.column_stack([x, y]))
    return segs


def hex_polygons_eqearth(df) -> tuple[list[np.ndarray], np.ndarray]:
    """
    Convierte hexágonos H3 res-4 a polígonos Equal Earth, filtrando estrictamente
    cualquier celda que cruce el antimeridiano para evitar líneas horizontales.
    """
    polys: list[np.ndarray] = []
    keep_idx: list[int] = []
    for idx, (h_hex, lon_c) in enumerate(zip(df["h4_hex"], df["lon"])):
        b = h3.cell_to_boundary(h_hex)
        lats = np.array([p[0] for p in b], dtype=np.float64)
        lons = np.array([p[1] for p in b], dtype=np.float64)
        lons_unwrapped = lon_c + ((lons - lon_c + 180.0) % 360.0) - 180.0
        if np.any(lons_unwrapped > 180.0) or np.any(lons_unwrapped < -180.0):
            # Recorte seguro en los bordes del antimeridiano para evitar cruce del globo
            if (np.max(lons) - np.min(lons)) > 180.0:
                continue
            lons_unwrapped = np.clip(lons_unwrapped, -179.95, 179.95)
        if (np.max(lons_unwrapped) - np.min(lons_unwrapped)) > 25.0:
            continue
        x, y = eqearth(lons_unwrapped, lats)
        polys.append(np.column_stack([x, y]))
        keep_idx.append(idx)
    return polys, np.array(keep_idx, dtype=np.int64)


def compute_panel_a_colors(df_sub) -> np.ndarray:
    """RGBA float [0..1] para Museos vs. Ciencia ciudadana + Sensores/eDNA."""
    n = len(df_sub)
    ph = df_sub["pct_human"].to_numpy(dtype=np.float64)
    ps = df_sub["pct_specimen"].to_numpy(dtype=np.float64)
    pm = df_sub["pct_machine"].to_numpy(dtype=np.float64)
    tot = df_sub["total_n"].to_numpy(dtype=np.float64)

    denom = ph + ps
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(denom > 0, (ph - ps) / denom, 0.0)
    t = np.clip(t, -1.0, 1.0)

    c_mus = np.array([155, 34, 38], dtype=float) / 255.0
    c_mid = np.array([239, 230, 213], dtype=float) / 255.0
    c_cit = np.array([2, 132, 199], dtype=float) / 255.0
    c_sen = np.array([124, 58, 237], dtype=float) / 255.0

    rgb = np.zeros((n, 3), dtype=np.float64)
    neg = t < 0
    pos = ~neg
    w_neg = (t[neg] + 1.0)[:, None]
    w_pos = t[pos][:, None]
    rgb[neg] = c_mus * (1.0 - w_neg) + c_mid * w_neg
    rgb[pos] = c_mid * (1.0 - w_pos) + c_cit * w_pos

    is_sen = (pm >= 50.0) & (pm >= ph) & (pm >= ps)
    rgb[is_sen] = c_sen

    alpha = np.clip(0.55 + 0.095 * np.log10(np.maximum(tot, 1.0)), 0.56, 0.96)
    rgba = np.column_stack([rgb, alpha])
    return rgba


def compute_panel_b_colors(df_sub) -> np.ndarray:
    """RGBA float [0..1] para % Aves."""
    n = len(df_sub)
    pa = np.clip(df_sub["pct_aves"].to_numpy(dtype=np.float64) / 100.0, 0.0, 1.0)
    tot = df_sub["total_n"].to_numpy(dtype=np.float64)

    c0 = np.array([71, 85, 105], dtype=float) / 255.0    # pizarra 0%
    c1 = np.array([245, 158, 11], dtype=float) / 255.0   # ámbar 50%
    c2 = np.array([225, 29, 72], dtype=float) / 255.0    # carmesí 100%

    rgb = np.zeros((n, 3), dtype=np.float64)
    low = pa < 0.5
    high = ~low
    w0 = (pa[low] * 2.0)[:, None]
    w1 = ((pa[high] - 0.5) * 2.0)[:, None]
    rgb[low] = c0 * (1.0 - w0) + c1 * w0
    rgb[high] = c1 * (1.0 - w1) + c2 * w1

    alpha = np.clip(0.52 + 0.095 * np.log10(np.maximum(tot, 1.0)), 0.54, 0.96)
    return np.column_stack([rgb, alpha])


def draw_callout(ax, lon: float, lat: float, dx: float, dy: float, text: str, ha: str = "left") -> None:
    x0, y0 = eqearth(np.array([lon]), np.array([lat]))
    x0, y0 = float(x0[0]), float(y0[0])
    ax.annotate(
        text,
        xy=(x0, y0),
        xytext=(x0 + dx, y0 + dy),
        ha=ha,
        va="center",
        fontsize=6.9,
        fontweight="bold",
        color="#FFFDF8",
        linespacing=1.22,
        bbox=dict(
            boxstyle="round,pad=0.28,rounding_size=0.14",
            facecolor="#0F172A",
            edgecolor="#94A3B8",
            linewidth=0.6,
            alpha=0.88,
        ),
        arrowprops=dict(
            arrowstyle="-",
            color="#0F172A",
            linewidth=0.9,
            shrinkA=0,
            shrinkB=2,
        ),
        zorder=8,
    )


def main() -> None:
    t0 = time.time()
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    g = stats["global"]
    conts = stats["continents"]
    bench = stats["benchmark"]

    con = duckdb.connect()
    df = con.execute(f"""
        SELECT h4_hex, lon, lat, total_n, pct_human, pct_specimen, pct_machine, pct_aves
        FROM read_parquet('{PARQUET_PATH.as_posix()}')
        ORDER BY total_n ASC
    """).df()

    print(f"Datos cargados ({len(df):,} hexágonos). Construyendo geometrías Equal Earth...", flush=True)
    land_patches, coast_segments = build_land_layers()
    grat_segs = build_graticule()
    polys, keep_idx = hex_polygons_eqearth(df)
    df_sub = df.iloc[keep_idx].reset_index(drop=True)
    print(f"Hexágonos proyectados: {len(polys):,} (excluidos antimeridiano: {len(df) - len(polys):,})", flush=True)

    rgba_a = compute_panel_a_colors(df_sub)
    rgba_b = compute_panel_b_colors(df_sub)

    all_xy = np.vstack(land_patches)
    xmin, ymin = np.nanmin(all_xy, axis=0)
    xmax, ymax = np.nanmax(all_xy, axis=0)
    xmin, xmax = xmin * 1.01, xmax * 1.01
    ymin, ymax = ymin * 1.02, ymax * 1.02
    data_aspect = (xmax - xmin) / (ymax - ymin)

    # -----------------------------------------------------------------------
    # Figura 18 x 11.6 in @ 300 dpi (5400 x 3480 px)
    # -----------------------------------------------------------------------
    FIG_W, FIG_H = 18.0, 11.6
    fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor=PAPER)
    apply_map_style(bg_color=PAPER, panel_color=OCEAN, text_color=INK)

    # --- CABECERA ---
    fig.text(
        0.024, 0.968,
        "#30DayMapChallenge 2026  ·  Día 27: New tool (DuckDB 2.0.1 + Spatial + Lonboard + MapLibre / Deck.gl)  ·  Malla H3 res. 4",
        fontsize=8.6, fontweight="bold", color=COL_MUSEUM, va="top",
    )
    fig.text(
        0.024, 0.944,
        "LOS DOS MAPAS DE LA VIDA",
        fontsize=28.0, fontweight="bold", color=INK, va="top",
    )
    fig.text(
        0.024, 0.896,
        f"Anatomía de {int(g['total_n']):,} registros de biodiversidad en GBIF ({int(g['hex_cells']):,} hexágonos): el {g['pct_human']:.1f}% son observaciones\n"
        f"humanas —{g['pct_aves_of_human']:.1f}% de ellas aves—, mientras el {g['pct_nonaves_of_preserved']:.1f}% de los especímenes de museos y herbarios documentan el resto de la vida",
        fontsize=11.3, color=SUBINK, va="top", linespacing=1.32,
    )

    # --- PANEL A: Mapa protagonista (Museos vs. Ciencia Ciudadana + Sensores) ---
    MA_X, MA_TOP = 0.024, 0.822
    MA_W = 0.615
    MA_H = (MA_W * FIG_W / data_aspect) / FIG_H
    MA_BOT = MA_TOP - MA_H

    fig.text(
        MA_X, MA_TOP + 0.015,
        "A.  ¿QUIÉN REGISTRA LA BIODIVERSIDAD?  CIENCIA CIUDADANA vs. MUSEOS Y SENSORES",
        fontsize=9.4, fontweight="bold", color=INK, va="bottom",
    )
    ax_a = fig.add_axes([MA_X, MA_BOT, MA_W, MA_H])
    ax_a.set_facecolor(OCEAN)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_edgecolor(FRAME)
        sp.set_linewidth(0.9)

    ax_a.add_collection(LineCollection(grat_segs, colors=GRAT_BLUE, linewidths=0.45, alpha=0.85, zorder=1))
    ax_a.add_collection(PatchCollection(
        [Polygon(p, closed=True) for p in land_patches],
        facecolors=LAND_SLATE, edgecolors="none", zorder=2,
    ))
    ax_a.add_collection(PolyCollection(
        polys, facecolors=rgba_a, edgecolors="none", linewidths=0, antialiased=False, zorder=3,
    ))
    ax_a.add_collection(LineCollection(coast_segments, colors=COAST_DARK, linewidths=0.35, alpha=0.6, zorder=4))
    ax_a.set_xlim(xmin, xmax)
    ax_a.set_ylim(ymin, ymax)
    ax_a.set_aspect("auto")

    # Anotaciones geográficas verificadas
    draw_callout(
        ax_a, -98.0, 39.0, -0.58, -0.30,
        f"Norteamérica (36.1% global)\n{conts[0]['pct_human']:.1f}% ciudadana · {conts[0]['pct_aves']:.1f}% Aves",
        ha="right",
    )
    draw_callout(
        ax_a, 10.0, 50.0, -0.50, 0.16,
        f"Europa (30.2% global)\n{conts[1]['pct_human']:.1f}% ciudadana · {conts[1]['pct_plantae']:.1f}% Plantas",
        ha="right",
    )
    draw_callout(
        ax_a, -62.0, -6.0, -0.50, -0.28,
        f"Amazonía / Sudamérica\n{conts[5]['pct_specimen']:.1f}% museos y herbarios",
        ha="right",
    )
    draw_callout(
        ax_a, 134.0, -25.0, 0.08, -0.34,
        f"Oceanía / Antártida\n{conts[3]['pct_machine']:.1f}%–{conts[7]['pct_machine']:.1f}% sensores y eDNA",
        ha="center",
    )

    # --- COLUMNA DERECHA DE PANEL A: Leyenda + KPIs + Stack "New tool" ---
    RX = 0.658
    RW = 0.318

    # Tarjeta 1: Leyenda de Panel A
    LEG_H = 0.162
    LEG_BOT = MA_TOP - LEG_H
    ax_leg = fig.add_axes([RX, LEG_BOT, RW, LEG_H])
    ax_leg.set_facecolor(CARD)
    for sp in ax_leg.spines.values():
        sp.set_edgecolor("#D6CFC0")
        sp.set_linewidth(0.8)
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])

    ax_leg.text(0.05, 0.90, "CÓMO LEER EL MAPA A", fontsize=8.6, fontweight="bold", color=INK, va="top")
    ax_leg.text(
        0.05, 0.77,
        "Balance por hexágono entre especímenes de colección\ny observaciones humanas (opacidad según log₁₀ N).",
        fontsize=7.3, color=MUTED, va="top", linespacing=1.28,
    )
    # Barra gradiente divergente
    n_grad = 120
    for i in range(n_grad):
        t = (i / (n_grad - 1)) * 2.0 - 1.0
        c_mus = np.array([155, 34, 38]) / 255.0
        c_mid = np.array([239, 230, 213]) / 255.0
        c_cit = np.array([2, 132, 199]) / 255.0
        col = c_mus * (-t) + c_mid * (1 + t) if t < 0 else c_mid * (1 - t) + c_cit * t
        ax_leg.add_patch(Rectangle((0.05 + 0.90 * (i / n_grad), 0.41), 0.90 / n_grad + 0.002, 0.11, facecolor=col, edgecolor="none"))
    ax_leg.add_patch(Rectangle((0.05, 0.41), 0.90, 0.11, facecolor="none", edgecolor=FRAME, lw=0.6))
    ax_leg.text(0.05, 0.36, "100% Museos", fontsize=7.0, fontweight="bold", color=COL_MUSEUM, ha="left", va="top")
    ax_leg.text(0.50, 0.36, "Híbrido", fontsize=7.0, color=MUTED, ha="center", va="top")
    ax_leg.text(0.95, 0.36, "100% Ciudadana", fontsize=7.0, fontweight="bold", color=COL_CITIZEN, ha="right", va="top")

    ax_leg.add_patch(Rectangle((0.05, 0.09), 0.055, 0.11, facecolor=COL_SENSOR, edgecolor=FRAME, lw=0.5))
    ax_leg.text(0.125, 0.145, "Sensores automáticos / eDNA (≥ 50% en celda)", fontsize=7.2, fontweight="bold", color=INK, va="center")

    # Tarjeta 2: La Paradoja de la Huella Territorial
    KPI_H = 0.148
    KPI_BOT = LEG_BOT - 0.014 - KPI_H
    ax_kpi = fig.add_axes([RX, KPI_BOT, RW, KPI_H])
    ax_kpi.set_facecolor(CARD)
    for sp in ax_kpi.spines.values():
        sp.set_edgecolor("#D6CFC0")
        sp.set_linewidth(0.8)
    ax_kpi.set_xlim(0, 1)
    ax_kpi.set_ylim(0, 1)
    ax_kpi.set_xticks([])
    ax_kpi.set_yticks([])

    ax_kpi.text(0.05, 0.90, "LA PARADOJA DE LA HUELLA TERRITORIAL", fontsize=8.4, fontweight="bold", color=INK, va="top")
    ax_kpi.text(
        0.05, 0.72,
        f"•  Ciencia ciudadana: {g['pct_human']:.1f}% de los registros,\n"
        f"   concentrados en {int(g['hex_citizen']):,} hexágonos (31.4%).",
        fontsize=7.3, color=COL_CITIZEN, fontweight="bold", va="top", linespacing=1.24,
    )
    ax_kpi.text(
        0.05, 0.43,
        f"•  Museos y herbarios: solo {g['pct_specimen']:.1f}% del volumen,\n"
        f"   pero dominan {int(g['hex_museum']):,} hexágonos (30.0%) del planeta.",
        fontsize=7.3, color=COL_MUSEUM, fontweight="bold", va="top", linespacing=1.24,
    )
    ax_kpi.text(
        0.05, 0.14,
        f"•  Sensores / eDNA: {g['pct_machine']:.1f}% ({int(g['hex_machine']):,} hex., sobre todo marinos).",
        fontsize=7.1, color=COL_SENSOR, fontweight="bold", va="top",
    )

    # Tarjeta 3: Flujo técnico "New tool"
    TOOL_TOP = KPI_BOT - 0.014
    ax_tool = fig.add_axes([RX, MA_BOT, RW, TOOL_TOP - MA_BOT])
    ax_tool.set_facecolor("#F0ECE1")
    for sp in ax_tool.spines.values():
        sp.set_edgecolor("#C7BFA9")
        sp.set_linewidth(0.8)
    ax_tool.set_xlim(0, 1)
    ax_tool.set_ylim(0, 1)
    ax_tool.set_xticks([])
    ax_tool.set_yticks([])

    ax_tool.text(0.05, 0.89, "FLUJO «NEW TOOL» SIN SERVIDOR", fontsize=8.4, fontweight="bold", color=INK, va="top")
    ax_tool.text(
        0.05, 0.72,
        f"1. DuckDB {bench['duckdb_version']} (httpfs): streaming columnar sobre\n"
        f"   {bench['remote_dataset_gb']:.1f} GB (122 particiones S3) reducido a {bench['local_parts_mb']:.2f} MB.\n"
        f"2. DuckDB Spatial: ST_Intersects (SPATIAL_JOIN)\n"
        f"   con países y ecorregiones exportado a {bench['parquet_output_mb']:.1f} MB.\n"
        f"3. Lonboard 0.17 (GeoArrow) + MapLibre / Deck.gl.",
        fontsize=7.15, color=SUBINK, va="top", linespacing=1.32,
    )
    ax_tool.text(
        0.05, 0.12,
        "Visor: ferdorannie.github.io/Repo30DayMapChallenge2026/day27/",
        fontsize=6.9, fontweight="bold", color=COL_MUSEUM, va="center",
    )

    # --- PANEL B (Inferior izquierdo): Sesgo Ornitológico (% Aves) ---
    MB_X = 0.024
    MB_W = 0.315
    MB_H = (MB_W * FIG_W / data_aspect) / FIG_H
    MB_BOT = 0.054
    MB_TOP = MB_BOT + MB_H

    fig.text(
        MB_X, MB_TOP + 0.013,
        f"B.  EL SESGO ORNITOLÓGICO ({g['pct_aves']:.1f}% SON AVES)",
        fontsize=9.1, fontweight="bold", color=INK, va="bottom",
    )
    ax_b = fig.add_axes([MB_X, MB_BOT, MB_W, MB_H])
    ax_b.set_facecolor(OCEAN)
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_edgecolor(FRAME)
        sp.set_linewidth(0.85)

    ax_b.add_collection(LineCollection(grat_segs, colors=GRAT_BLUE, linewidths=0.35, alpha=0.8, zorder=1))
    ax_b.add_collection(PatchCollection(
        [Polygon(p, closed=True) for p in land_patches],
        facecolors=LAND_SLATE, edgecolors="none", zorder=2,
    ))
    ax_b.add_collection(PolyCollection(
        polys, facecolors=rgba_b, edgecolors="none", linewidths=0, antialiased=False, zorder=3,
    ))
    ax_b.add_collection(LineCollection(coast_segments, colors=COAST_DARK, linewidths=0.25, alpha=0.5, zorder=4))
    ax_b.set_xlim(xmin, xmax)
    ax_b.set_ylim(ymin, ymax)
    ax_b.set_aspect("auto")

    # Mini leyenda embebida dentro de Panel B (esquina inferior izquierda sobre el Pacífico Sur)
    c0 = np.array([71, 85, 105]) / 255.0
    c1 = np.array([245, 158, 11]) / 255.0
    c2 = np.array([225, 29, 72]) / 255.0
    ax_bl = fig.add_axes([MB_X + 0.010, MB_BOT + 0.012, 0.115, 0.038])
    ax_bl.set_facecolor("#FAF8F2")
    for sp in ax_bl.spines.values():
        sp.set_edgecolor(FRAME)
        sp.set_linewidth(0.5)
    ax_bl.set_xlim(0, 1)
    ax_bl.set_ylim(0, 1)
    ax_bl.set_xticks([])
    ax_bl.set_yticks([])
    for i in range(60):
        u = i / 59.0
        col = c0 * (1 - 2 * u) + c1 * (2 * u) if u < 0.5 else c1 * (2 - 2 * u) + c2 * (2 * u - 1)
        ax_bl.add_patch(Rectangle((0.06 + 0.88 * (i / 60.0), 0.48), 0.88 / 60.0 + 0.005, 0.30, facecolor=col, edgecolor="none"))
    ax_bl.text(0.06, 0.22, "0% Aves", fontsize=5.8, color=INK, ha="left", va="center")
    ax_bl.text(0.50, 0.22, "50%", fontsize=5.8, color=INK, ha="center", va="center")
    ax_bl.text(0.94, 0.22, "100%", fontsize=5.8, fontweight="bold", color=COL_BIRD_HIGH, ha="right", va="center")

    # --- PANEL C (Inferior derecho): Comparativa por Macro-región ---
    MC_X = 0.362
    MC_W = 0.614
    MC_BOT = MB_BOT
    MC_H = MB_H

    fig.text(
        MC_X, MB_TOP + 0.013,
        "C.  ASIMETRÍA REGIONAL: COMPOSICIÓN TAXONÓMICA Y PESO DE MUSEOS / SENSORES POR MACRO-REGIÓN",
        fontsize=9.1, fontweight="bold", color=INK, va="bottom",
    )
    ax_c = fig.add_axes([MC_X, MC_BOT, MC_W, MC_H])
    ax_c.set_facecolor(CARD)
    for sp in ax_c.spines.values():
        sp.set_edgecolor(FRAME)
        sp.set_linewidth(0.85)
    ax_c.set_xlim(0, 1)
    ax_c.set_ylim(0, 1)
    ax_c.set_xticks([])
    ax_c.set_yticks([])

    # Leyenda superior dentro de Panel C
    tax_cols = [
        ("Aves", "#E11D48"),
        ("Plantas", "#15803D"),
        ("Insectos", "#D97706"),
        ("Otros animales", "#0284C7"),
        ("Hongos / Microb.", "#64748B"),
    ]
    lx = 0.20
    for lbl, col in tax_cols:
        ax_c.add_patch(Rectangle((lx, 0.915), 0.015, 0.038, facecolor=col, edgecolor="none"))
        ax_c.text(lx + 0.020, 0.934, lbl, fontsize=7.1, fontweight="bold", color=INK, va="center")
        lx += 0.135 if lbl != "Otros animales" else 0.165

    ax_c.text(0.755, 0.855, "Taxonomía (100% del volumen)", fontsize=6.9, color=MUTED, ha="right", va="center", style="italic")
    ax_c.text(0.785, 0.855, "Fuente (%)", fontsize=7.0, fontweight="bold", color=INK, ha="left", va="center")

    # 8 filas ordenadas por volumen total
    y_top = 0.775
    row_step = 0.095
    bar_x0 = 0.215
    bar_w = 0.540
    bar_h = 0.060

    for idx, c in enumerate(conts):
        yc = y_top - idx * row_step
        name = c["macro_region"]
        share = c["share_global_pct"]
        vol_m = c["total_n"] / 1e6
        vol_lbl = f"{vol_m:,.0f}M" if vol_m >= 10 else f"{vol_m:.1f}M"

        ax_c.text(
            bar_x0 - 0.012, yc,
            f"{name} ({share:.1f}% · {vol_lbl})",
            fontsize=7.1, fontweight="bold", color=INK, ha="right", va="center",
        )

        segs = [
            (c["pct_aves"], "#E11D48"),
            (c["pct_plantae"], "#15803D"),
            (c["pct_insecta"], "#D97706"),
            (c["pct_other_animalia"], "#0284C7"),
            (c["pct_fungi"] + c["pct_other_life"], "#64748B"),
        ]
        x_cur = bar_x0
        for pct, col in segs:
            w_s = bar_w * (pct / 100.0)
            ax_c.add_patch(Rectangle((x_cur, yc - bar_h / 2), w_s, bar_h, facecolor=col, edgecolor="white", lw=0.45))
            if pct >= 11.0:
                ax_c.text(
                    x_cur + w_s / 2, yc,
                    f"{pct:.0f}%",
                    fontsize=6.4, fontweight="bold", color="white", ha="center", va="center",
                )
            x_cur += w_s

        # Columna derecha con desglose de fuente (Ciudadana / Museos / Sensores)
        ax_c.text(
            0.772, yc,
            f"Ciud. {c['pct_human']:.0f}%  ·  Mus. {c['pct_specimen']:.1f}%  ·  Sens. {c['pct_machine']:.1f}%",
            fontsize=6.75, color=SUBINK, ha="left", va="center",
        )

    # --- PIE DE FIGURA ---
    caption_str = map_caption(
        27,
        "New tool (DuckDB 2.0.1 + Spatial + Lonboard + MapLibre / Deck.gl)",
        "GBIF Occurrence Snapshot 2026-09 (Source Cooperative / AWS Open Data · 3,570 M reg.), WWF Ecoregions 2017 y Natural Earth 50m",
    )
    fig.text(
        0.024, 0.012,
        caption_str,
        fontsize=7.4, color=MUTED, ha="left", va="bottom", linespacing=1.32,
    )
    fig.text(
        0.976, 0.012,
        "Proyección global: Equal Earth  ·  Malla discreta: Uber H3 resolución 4 (~1,770 km²/celda)\n"
        "Nota: los hexágonos costeros con centroide en mar se asignan a Océanos; densidad de registros ≠ riqueza real de especies",
        fontsize=7.0, color=LIGHT_MUTED, ha="right", va="bottom", linespacing=1.32,
    )

    print("Guardando póster 300 dpi y versión de galería...", flush=True)
    fig.savefig(OUT_HIGH, dpi=300, facecolor=PAPER)
    plt.close(fig)
    print(f"  [OK] Alta resolución: {OUT_HIGH} ({OUT_HIGH.stat().st_size / 1e6:.2f} MB)")

    im = Image.open(OUT_HIGH)
    gal_w = 1800
    gal_h = int(im.height * (gal_w / im.width))
    im_gal = im.resize((gal_w, gal_h), Image.Resampling.LANCZOS)
    im_gal.save(OUT_GALLERY, format="PNG", optimize=True)
    print(f"  [OK] Galería:         {OUT_GALLERY} ({gal_w}x{gal_h}, {OUT_GALLERY.stat().st_size / 1024:.0f} KB)")
    print(f"Completado en {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()
