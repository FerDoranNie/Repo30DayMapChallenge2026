"""
Día 21 — OpenStreetMap
03 — Póster: Oasis urbanos. Accesibilidad peatonal a áreas verdes en ciudades de México.

Composición tipo atlas: ocho ciudades en pequeños múltiplos, cada hexágono H3
coloreado por los minutos caminando al área verde más cercana, más un ranking
nacional, distribución agregada y leyenda continua.

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import geopandas as gpd
import h3
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "utils"))
from theme_map2026 import map_caption  # noqa: E402

PROC = ROOT / "data" / "processed" / "day21"
RAW = ROOT / "data" / "raw" / "day21"
OUT_HI = ROOT / "outputs" / "high_res"
OUT_LO = ROOT / "outputs" / "gallery"
OUT_HI.mkdir(parents=True, exist_ok=True)
OUT_LO.mkdir(parents=True, exist_ok=True)

CREAM = "#F7F4EB"
INK = "#0F172A"
SLATE = "#334155"
MUTED = "#6B7A90"
PANEL = "#DCE6F2"
LAND = "#F1EDE2"
FRAME = "#94A3B8"

TITLE_FONT = "Georgia"
BODY_FONT = "Source Sans Pro"

CMAP = LinearSegmentedColormap.from_list(
    "oasis",
    [
        (0.00, "#0B3B36"),
        (0.12, "#14574C"),
        (0.28, "#2E7D5B"),
        (0.44, "#6FA36B"),
        (0.58, "#B9BF73"),
        (0.70, "#DCB56A"),
        (0.82, "#C97C42"),
        (0.92, "#A6432F"),
        (1.00, "#6E2320"),
    ],
)
NORM = Normalize(vmin=0, vmax=20)

CITY_NAMES = {
    "cdmx": "Ciudad de México",
    "guadalajara": "Guadalajara",
    "monterrey": "Monterrey",
    "puebla": "Puebla",
    "merida": "Mérida",
    "queretaro": "Querétaro",
    "leon": "León",
    "tijuana": "Tijuana",
}
PANEL_ORDER = ["cdmx", "guadalajara", "monterrey", "puebla", "merida", "queretaro", "leon", "tijuana"]

NUMEROS = {5: "cinco", 6: "seis", 7: "siete", 8: "ocho", 9: "nueve", 10: "diez"}


def load_city(slug: str, bounds: gpd.GeoDataFrame):
    hp = PROC / f"{slug}_hexes.csv"
    rp = PROC / f"{slug}_resumen.json"
    if not hp.exists() or not rp.exists():
        return None
    hexes = pd.read_csv(hp)
    hexes = hexes[hexes["urbano"]].dropna(subset=["minutos"])
    if hexes.empty:
        return None
    resumen = json.loads(rp.read_text(encoding="utf-8"))

    b = bounds[bounds["slug"] == slug]
    if len(b) == 0:
        geom = Polygon(
            [
                (hexes.lon.min(), hexes.lat.min()),
                (hexes.lon.max(), hexes.lat.min()),
                (hexes.lon.max(), hexes.lat.max()),
                (hexes.lon.min(), hexes.lat.max()),
            ]
        )
        boundary = gpd.GeoDataFrame({"slug": [slug]}, geometry=[geom], crs=4326)
    else:
        boundary = b

    polys = []
    for hid in hexes["hex"]:
        pts = h3.cell_to_boundary(hid)
        polys.append(Polygon([(lon, lat) for lat, lon in pts]))
    hgdf = gpd.GeoDataFrame(hexes[["minutos"]].copy(), geometry=polys, crs=4326)

    boundary = boundary.to_crs(6372)
    hgdf = hgdf.to_crs(6372)
    return {"hexes": hgdf, "boundary": boundary, "resumen": resumen}


def draw_panel(ax, data, slug):
    boundary = data["boundary"]
    hgdf = data["hexes"]
    res = data["resumen"]

    ax.set_facecolor(PANEL)
    for sp in ax.spines.values():
        sp.set_color(FRAME)
        sp.set_linewidth(0.9)
        sp.set_zorder(30)

    boundary.plot(ax=ax, facecolor=LAND, edgecolor="none", zorder=1)

    verts = [np.asarray(g.exterior.coords) / 1000.0 for g in hgdf.geometry]
    vals = hgdf["minutos"].to_numpy()
    pc = PolyCollection(verts, facecolors=CMAP(NORM(vals)), edgecolors="none", zorder=3, rasterized=True)
    ax.add_collection(pc)
    boundary.boundary.plot(ax=ax, color="#7F93AC", linewidth=0.7, zorder=4)

    minx, miny, maxx, maxy = hgdf.total_bounds / 1000.0
    padx = (maxx - minx) * 0.025 + 0.5
    pady = (maxy - miny) * 0.025 + 0.5
    ax.set_xlim(minx - padx, maxx + padx)
    ax.set_ylim(miny - pady, maxy + pady)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)

    # escala gráfica
    x0, y0 = minx - padx * 0.3, miny - pady * 0.42
    ax.plot([x0, x0 + 5], [y0, y0], color=INK, lw=2.4, solid_capstyle="butt", zorder=20)
    for xx in (x0, x0 + 5):
        ax.plot([xx, xx], [y0 - 0.5, y0 + 0.5], color=INK, lw=1.0, zorder=20)
    ax.text(x0 + 2.5, y0 + 0.85, "5 km", ha="center", va="bottom", fontsize=5.6,
            color=INK, fontfamily=BODY_FONT, zorder=20)


def draw_ranking(ax, tabla: pd.DataFrame):
    ax.set_facecolor(CREAM)
    ax.set_xlim(0, 108)
    ax.set_ylim(-0.9, len(tabla) + 0.15)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="x", labelsize=6, colors=MUTED, length=2, width=0.5, pad=1)
    ax.tick_params(axis="y", length=0, pad=2, labelsize=7.8, colors=INK)
    ax.grid(axis="x", color="#D9D3C4", lw=0.5, zorder=0)
    ax.set_axisbelow(True)

    for i, row in tabla.reset_index(drop=True).iterrows():
        y = len(tabla) - 1 - i
        p5, p10, p15 = row["pct_5min"], row["pct_10min"], row["pct_15min"]
        ax.barh(y, p5, height=0.5, color="#14574C", zorder=3)
        ax.barh(y, p10 - p5, left=p5, height=0.5, color="#6FA36B", zorder=3)
        ax.barh(y, p15 - p10, left=p10, height=0.5, color="#C97C42", zorder=3)
        ax.barh(y, 100 - p15, left=p15, height=0.5, color="#D9D3C4", zorder=3)
        ax.text(p15 + 2, y, f"{p10:.0f}% a 10 min", ha="left", va="center", fontsize=6.2,
                color=SLATE, fontfamily=BODY_FONT)

    ax.set_yticks(range(len(tabla)))
    ax.set_yticklabels([CITY_NAMES.get(c, c) for c in tabla["ciudad"]][::-1], fontfamily=BODY_FONT)
    ax.set_xlabel("% de la mancha urbana", fontsize=6.4, color=MUTED, fontfamily=BODY_FONT, labelpad=2)


def draw_scatter(ax, tabla: pd.DataFrame):
    """Cobertura medida vs. densidad de áreas verdes mapeadas en OSM."""
    x = tabla["verde_pct_urbano"].to_numpy()
    y = tabla["pct_10min"].to_numpy()
    rho = np.corrcoef(np.argsort(np.argsort(x)), np.argsort(np.argsort(y)))[0, 1]

    ax.set_facecolor(CREAM)
    for sp in ax.spines.values():
        sp.set_color("#D9D3C4")
        sp.set_linewidth(0.6)
    ax.set_xlim(0, max(x) * 1.25 + 1)
    ax.set_ylim(0, 100)
    ax.tick_params(labelsize=6, colors=MUTED, length=2, width=0.5)
    ax.grid(color="#E7E1D2", lw=0.5, zorder=0)
    ax.set_axisbelow(True)
    ax.set_xlabel("Áreas verdes mapeadas (% de la mancha urbana)", fontsize=6.4, color=MUTED,
                  fontfamily=BODY_FONT, labelpad=3)
    ax.set_ylabel("% de mancha a ≤10 min", fontsize=6.4, color=MUTED, fontfamily=BODY_FONT,
                  labelpad=3)

    ax.scatter(x, y, s=46, color=CMAP(NORM(y)), edgecolor=CREAM, linewidth=0.9, zorder=4)
    desplazamientos = {"guadalajara": (6, 3), "merida": (6, -8), "puebla": (6, 4),
                       "leon": (6, 4), "tijuana": (6, 4), "queretaro": (-6, 6),
                       "monterrey": (-6, -12), "cdmx": (6, 5)}
    for xi, yi, slug in zip(x, y, tabla["ciudad"]):
        dx, dy = desplazamientos.get(slug, (5, 4))
        ax.annotate(CITY_NAMES.get(slug, slug), (xi, yi), xytext=(dx, dy),
                    textcoords="offset points", fontsize=5.8, color=SLATE,
                    fontfamily=BODY_FONT, ha="left" if dx > 0 else "right")
    ax.text(0.98, 0.06, f"ρ de Spearman = {rho:.2f}", transform=ax.transAxes, ha="right",
            va="bottom", fontsize=6.2, color=MUTED, fontfamily=BODY_FONT)


def draw_legend(fig, rect):
    cax = fig.add_axes(rect)
    cb = mpl.colorbar.ColorbarBase(cax, cmap=CMAP, norm=NORM, orientation="horizontal")
    cb.outline.set_edgecolor(FRAME)
    cb.outline.set_linewidth(0.6)
    cb.set_ticks([0, 5, 10, 15, 20])
    cb.ax.tick_params(labelsize=6.5, colors=SLATE, length=2, width=0.5, pad=2)
    cb.set_label("Minutos caminando al área verde más cercana", fontsize=6.8, color=SLATE,
                 fontfamily=BODY_FONT, labelpad=4)


def main() -> None:
    bounds = gpd.read_file(RAW / "boundaries.gpkg").to_crs(4326)
    data = {}
    for slug in PANEL_ORDER:
        d = load_city(slug, bounds)
        if d is not None:
            data[slug] = d
    if not data:
        raise SystemExit("No hay datos procesados todavía en data/processed/day21/")

    tabla = pd.DataFrame([d["resumen"] for d in data.values()]).sort_values("pct_10min", ascending=False)
    hexes_all = pd.concat([d["hexes"] for d in data.values()], ignore_index=True)
    print(tabla[["ciudad", "hexes_urbanos", "pct_5min", "pct_10min", "pct_desierto", "min_mediana"]].to_string(index=False))

    fig = plt.figure(figsize=(15, 15.4), facecolor=CREAM)

    # ---------------- encabezado ----------------
    fig.text(0.05, 0.978, "DÍA 21 · OPENSTREETMAP", fontsize=8.6, color=MUTED,
             fontfamily=BODY_FONT, va="top", ha="left", fontweight="bold")
    fig.text(0.05, 0.964, "OASIS URBANOS", fontsize=42, fontweight="bold", color=INK,
             fontfamily=TITLE_FONT, va="top", ha="left")
    fig.text(0.05, 0.921,
             f"Accesibilidad peatonal a áreas verdes en {NUMEROS.get(len(data), str(len(data)))} ciudades de México",
             fontsize=15, color=SLATE, fontfamily=TITLE_FONT, va="top", ha="left")
    fig.text(0.05, 0.902,
             "Cada hexágono (~0.74 km²) indica los minutos que toma caminar hasta el parque, jardín o bosque urbano más cercano.",
             fontsize=8.4, color=MUTED, fontfamily=BODY_FONT, va="top", ha="left")
    fig.add_artist(mpl.lines.Line2D([0.05, 0.95], [0.890, 0.890], color=FRAME, lw=0.8))

    # titulares de contexto (extremo derecho del encabezado)
    mejor = tabla.iloc[0]
    peor = tabla.iloc[-1]
    fig.text(0.95, 0.980, "MEJOR COBERTURA", fontsize=6.2, color=MUTED, ha="right", va="top",
             fontfamily=BODY_FONT, fontweight="bold")
    fig.text(0.95, 0.967, f"{CITY_NAMES.get(mejor['ciudad'])} · {mejor['pct_10min']:.0f}%", fontsize=9.4,
             color=INK, ha="right", va="top", fontfamily=TITLE_FONT, fontweight="bold")
    fig.text(0.95, 0.943, "MAYOR DESIERTO VERDE", fontsize=6.2, color=MUTED, ha="right", va="top",
             fontfamily=BODY_FONT, fontweight="bold")
    fig.text(0.95, 0.930, f"{CITY_NAMES.get(peor['ciudad'])} · {peor['pct_desierto']:.0f}% a >15 min", fontsize=9.4,
             color=INK, ha="right", va="top", fontfamily=TITLE_FONT, fontweight="bold")

    # ---------------- pequeños múltiplos (paneles cuadrados) ----------------
    n = len(data)
    ncols = 4
    nrows = int(np.ceil(n / ncols))
    left, right = 0.05, 0.95
    gap = 0.014
    w = (right - left - (ncols - 1) * gap) / ncols
    h = w * 15 / 15.4 * 0.97
    row_gap = gap + 0.034
    top = 0.872
    for k, slug in enumerate([s for s in PANEL_ORDER if s in data]):
        r, c = divmod(k, ncols)
        x = left + c * (w + gap)
        y = top - (r + 1) * h - r * row_gap
        ax = fig.add_axes([x, y, w, h])
        draw_panel(ax, data[slug], slug)
        res = data[slug]["resumen"]
        fig.text(x + 0.004, y - 0.010, CITY_NAMES.get(slug, slug), fontsize=7.6,
                 color=INK, fontfamily=TITLE_FONT, fontweight="bold", va="top", ha="left")
        fig.text(x + w - 0.004, y - 0.010, f"{res['pct_10min']:.0f}% a ≤10 min",
                 fontsize=7.6, color=SLATE, fontfamily=BODY_FONT, va="top", ha="right")

    fig.add_artist(mpl.lines.Line2D([0.05, 0.95], [0.352, 0.352], color=FRAME, lw=0.6))

    # ---------------- banda inferior ----------------
    ax_rank = fig.add_axes([0.115, 0.090, 0.36, 0.19])
    draw_ranking(ax_rank, tabla)
    fig.text(0.115, 0.325, "Ranking nacional", fontsize=11.5, fontweight="bold", color=INK,
             fontfamily=TITLE_FONT, va="bottom", ha="left")
    fig.text(0.115, 0.315, "Tiempo de caminata al área verde más cercana", fontsize=7,
             color=MUTED, fontfamily=BODY_FONT, va="bottom", ha="left")

    fig.text(0.575, 0.325, "Acceso vs. mapeo de áreas verdes", fontsize=11.5, fontweight="bold",
             color=INK, fontfamily=TITLE_FONT, va="bottom", ha="left")
    fig.text(0.575, 0.315, "Cada punto es una ciudad; el eje horizontal mide cuánto verde hay mapeado",
             fontsize=7, color=MUTED, fontfamily=BODY_FONT, va="bottom", ha="left")
    ax_dist = fig.add_axes([0.630, 0.152, 0.280, 0.128])
    draw_scatter(ax_dist, tabla)

    draw_legend(fig, [0.575, 0.098, 0.235, 0.015])

    fig.text(0.575, 0.072,
             "Verde = oasis urbano (≤10 min) · Ladrillo = desierto verde (>15 min)\n"
             "Azul = fuera del tejido urbano analizado · Fuente: OpenStreetMap",
             fontsize=6.4, color=SLATE, fontfamily=BODY_FONT, va="top", linespacing=1.6)

    # ---------------- pie ----------------
    fig.add_artist(mpl.lines.Line2D([0.05, 0.95], [0.058, 0.058], color=FRAME, lw=0.6))
    fig.text(0.05, 0.044,
             map_caption(
                 21, "OpenStreetMap",
                 "OpenStreetMap contributors (ODbL) · red peatonal y áreas verdes públicas ≥0.5 ha · velocidad de 4.8 km/h",
             ),
             fontsize=7.2, color=SLATE, fontfamily=BODY_FONT, va="top", linespacing=1.6)
    fig.text(0.05, 0.016,
             "Metodología: grafo peatonal y vial de OSM (footway, pedestrian, residential, living_street, path, steps + avenidas y calles de servicio); "
             "Dijkstra multi-fuente desde los nodos a ≤80 m de cada área verde;\nmediana por hexágono H3 resolución 8; "
             "mancha urbana = celdas con ≥4 nodos y ≥6 km de red vial.",
             fontsize=6.4, color=MUTED, fontfamily=BODY_FONT, va="top", linespacing=1.5)

    base = "day21_openstreetmap_oasis_urbanos"
    for folder, dpi in ((OUT_HI, 260), (OUT_LO, 110)):
        final = folder / f"{base}.png"
        tmp = folder / f"{base}__tmp.png"
        fig.savefig(tmp, dpi=dpi, facecolor=CREAM, bbox_inches="tight", pad_inches=0.2)
        for intento in range(6):
            try:
                os.replace(tmp, final)
                break
            except OSError:
                time.sleep(1.5)
        else:
            print(f"  aviso: no se pudo reemplazar {final}, se conserva {tmp.name}")
    plt.close(fig)
    print(f"OK -> {OUT_HI / (base + '.png')}")


if __name__ == "__main__":
    main()

