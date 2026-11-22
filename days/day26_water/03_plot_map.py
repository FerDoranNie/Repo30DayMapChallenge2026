"""
Día 26 — Water
"La sed de un país": estrés hídrico y sobreexplotación de los 653 acuíferos
de México.

Genera:
    outputs/high_res/day26_water_sed_de_un_pais.png
    outputs/gallery/day26_water_sed_de_un_pais.png
"""

import json
import os
import sys

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

sys.path.insert(0, os.path.abspath("utils"))
from theme_map2026 import apply_map_style, map_caption

# ----------------------------------------------------------------------------
# Paleta
# ----------------------------------------------------------------------------
PAPER = "#F7F4EB"
OCEAN = "#DCE6F2"
LAND = "#EDE7D8"
INK = "#0F172A"
SLATE = "#334155"
MUTED = "#475569"
TERRA = "#A9562F"
DEEP = "#7C2D22"
RULE = "#C9BFA9"
BORDER = "#94A3B8"

POS = "#BCD3DF"
CLASES = ["#F4DEC6", "#EBC09A", "#DE9A6B", "#CC7048", "#AE4E31", "#82301F"]
BINS = [0, 1, 5, 20, 50, 150, 1e9]
BIN_LABELS = ["< 1", "1 – 5", "5 – 20", "20 – 50", "50 – 150", "> 150"]

# Caja del mapa (figura): x, y, ancho, alto
# La relación de la caja coincide con la de la ventana (3,085 × 2,135 km)
# para que el marco no deje franjas de papel alrededor del mapa.
MAP = [0.028, 0.160, 0.582, 0.625]
X0, Y0, MW, MH = MAP

NOMBRE_CORTO = {
    "Zona Metropolitana de la Cd. de México": "ZM Cd. de México",
    "Principal-Región Lagunera": "La Laguna",
    "Laguna de Santa María": "Laguna Sta. María",
    "Laguna de Tarabillas": "Laguna Tarabillas",
    "Laguna de Hormigas": "Laguna Hormigas",
    "Laguna la Vieja": "Laguna La Vieja",
}

# Etiquetas: clave -> (dx, dy en puntos, ha, va)
ETIQUETAS = {
    "0847": (10, 50, "left", "center"),    # Los Juncos
    "0210": (-6, 26, "center", "center"),  # Valle de Mexicali
    "0523": (-34, 32, "right", "center"),  # La Laguna
    "1115": (14, 50, "left", "center"),    # Valle de Celaya
}

# Etiqueta del Valle de México, en el Pacífico al sur del país
ANOTACION = ("0901", "Valle de México", (2_355_000, 690_000), "left")


def cargar():
    ac = gpd.read_file("data/processed/day26/acuiferos.gpkg").to_crs(6372)
    est = gpd.read_file("data/raw/day01/mexico_states.geojson").to_crs(6372)
    with open("data/processed/day26/stats.json", encoding="utf-8") as f:
        stats = json.load(f)
    top = pd.read_csv("data/processed/day26/top_deficit.csv")
    return ac, est, stats, top


def graticula(ax):
    from shapely.geometry import LineString
    lineas = [LineString([(lon, 12), (lon, 35)]) for lon in range(-118, -84, 5)]
    lineas += [LineString([(-120, lat), (-84, lat)]) for lat in range(10, 36, 5)]
    g = gpd.GeoSeries(lineas, crs=4326).to_crs(6372)
    for ln in g:
        xs, ys = ln.xy
        ax.plot(xs, ys, color="#B6C7DB", lw=0.35, alpha=0.5, zorder=1)


def panel_diagnostico(fig, stats):
    x = 0.664
    fig.text(x, 0.862, "EL DIAGNÓSTICO", fontsize=7.6, fontweight="bold",
             color=TERRA, ha="left", va="bottom")
    fig.add_artist(Line2D([x, 0.972], [0.852, 0.852], color=RULE, lw=0.7))

    fig.text(x, 0.790, "286", fontsize=56, fontweight="bold", color=DEEP,
             ha="left", va="baseline")
    fig.text(x + 0.100, 0.796, "de 653", fontsize=13, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, 0.754, "acuíferos sin disponibilidad de agua subterránea",
             fontsize=9.2, color=SLATE, ha="left", va="top")

    # Barra 44 %
    axb = fig.add_axes([x, 0.702, 0.308, 0.013])
    pct = stats["pct_sin_disponibilidad"] / 100
    axb.barh([0], [pct], color=DEEP, height=1, zorder=2)
    axb.barh([0], [1 - pct], left=[pct], color="#C9D8E2", height=1, zorder=2)
    axb.set_xlim(0, 1); axb.set_ylim(-0.5, 0.5); axb.axis("off")
    fig.text(x, 0.721, f"{stats['pct_sin_disponibilidad']:.0f}% del total",
             fontsize=8.2, color=DEEP, fontweight="bold", ha="left", va="bottom")
    fig.text(x + 0.308, 0.721, "367 con disponibilidad", fontsize=7.4,
             color=MUTED, ha="right", va="bottom")
    fig.text(x, 0.690,
             "792,616 km² en déficit (41% de la superficie) · 26 estados · 11 regiones",
             fontsize=7.2, color=MUTED, ha="left", va="top")

    y = 0.648
    fig.text(x, y, "9,316", fontsize=23, fontweight="bold", color=INK,
             ha="left", va="baseline")
    fig.text(x + 0.069, y + 0.002, "hm³/año", fontsize=9.6, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.016, "déficit acumulado de agua subterránea",
             fontsize=8.2, color=SLATE, ha="left", va="top")

    y = 0.578
    fig.text(x, y, "77.6", fontsize=23, fontweight="bold", color=INK,
             ha="left", va="baseline")
    fig.text(x + 0.056, y + 0.002, "millones", fontsize=9.6, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.016, "personas viven sobre ellos (62% de la población)",
             fontsize=8.2, color=SLATE, ha="left", va="top")

    y = 0.518
    fig.text(x, y, "107", fontsize=16, fontweight="bold", color=INK,
             ha="left", va="baseline")
    fig.text(x + 0.031, y, "sobreexplotados", fontsize=7.6, color=MUTED,
             ha="left", va="baseline")
    fig.text(x + 0.148, y, "179", fontsize=16, fontweight="bold", color=INK,
             ha="left", va="baseline")
    fig.text(x + 0.179, y, "subexplotados", fontsize=7.6, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.015, "condición de los 286 acuíferos sin disponibilidad",
             fontsize=7.4, color=SLATE, ha="left", va="top")


def panel_barras(fig, top):
    fig.text(0.664, 0.468, "LOS MAYORES DÉFICITS", fontsize=7.6,
             fontweight="bold", color=TERRA, ha="left", va="bottom")
    fig.text(0.664, 0.456, "volumen anual en déficit (hm³)", fontsize=7.0,
             color=MUTED, ha="left", va="top")

    x0, y0, w, h = 0.725, 0.088, 0.247, 0.350

    t = top.head(10).copy()
    t["short"] = t["nombre"].map(lambda s: NOMBRE_CORTO.get(s, s))
    t = t.iloc[::-1]

    ax = fig.add_axes([x0, y0, w, h])
    ax.set_facecolor(PAPER)
    ax.barh(range(len(t)), t["deficit_hm3"], color="#C9724A", height=0.62,
            zorder=2)
    ax.barh(range(len(t)), t["deficit_hm3"], color="none",
            edgecolor="#8E3B25", lw=0.4, height=0.62, zorder=3)
    for i, v in enumerate(t["deficit_hm3"]):
        ax.text(v + 7, i, f"{v:,.0f}", va="center", ha="left", fontsize=6.4,
                color=SLATE)
    ax.set_yticks(range(len(t)))
    ax.set_yticklabels(t["short"], fontsize=6.6, color=INK)
    ax.set_xlim(0, 610)
    ax.tick_params(axis="x", labelsize=6.0, colors=MUTED, length=2, width=0.5)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.grid(axis="x", color=RULE, lw=0.4, alpha=0.7, zorder=0)
    ax.set_axisbelow(True)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.spines["bottom"].set_linewidth(0.6)


def escala(ax):
    """Barra de escala aproximada (proyección equivalente de México)."""
    x1, y, largo = 1_250_000, 400_000, 500_000
    ax.plot([x1, x1 + largo], [y, y], color=INK, lw=1.1, zorder=40,
            solid_capstyle="butt")
    for xx in (x1, x1 + largo):
        ax.plot([xx, xx], [y - 22_000, y + 22_000], color=INK, lw=0.7,
                zorder=40)
    ax.text(x1 + largo / 2, y + 34_000, "500 km", ha="center", va="bottom",
            fontsize=6.6, color=SLATE, zorder=40)


def callout_rio_bravo(fig):
    """Cifra destacada en el Pacífico: el peso de la región Río Bravo."""
    r = pd.read_csv("data/processed/day26/rha.csv")
    rb = r[r.rha_display == "Río Bravo"].iloc[0]
    pct = 100 * rb.deficit / r.deficit.sum()

    x = 0.050
    fig.text(x, 0.356, f"{pct:.0f}%", fontsize=42, fontweight="bold",
             color=DEEP, ha="left", va="baseline")
    fig.text(x, 0.334, "del déficit nacional de agua subterránea\n"
                       "se concentra en una sola región:",
             fontsize=7.8, color=SLATE, ha="left", va="top", linespacing=1.5)
    fig.text(x, 0.292, "RÍO BRAVO", fontsize=9.2, fontweight="bold",
             color=TERRA, ha="left", va="top")
    fig.text(x, 0.276,
             f"{rb.n_sin:.0f} acuíferos sin disponibilidad\n{rb.deficit:,.0f} hm³/año de déficit",
             fontsize=7.4, color=MUTED, ha="left", va="top", linespacing=1.5)


def leyenda(fig):
    """Leyenda horizontal bajo el mapa."""
    x0 = 0.028
    fig.text(x0, 0.134, "SIN DISPONIBILIDAD · 286 ACUÍFEROS", fontsize=6.4,
             fontweight="bold", color=TERRA, ha="left", va="bottom")

    ax = fig.add_axes([x0, 0.106, 0.330, 0.020])
    ax.set_xlim(0, 6); ax.set_ylim(0, 1); ax.axis("off")
    for i, c in enumerate(CLASES):
        ax.add_patch(Rectangle((i + 0.05, 0.10), 0.90, 0.80, facecolor=c,
                               edgecolor="#FFFFFF", lw=0.5))
        fig.text(x0 + (i + 0.5) * 0.330 / 6, 0.100, BIN_LABELS[i],
                 fontsize=6.2, color=MUTED, ha="center", va="top")
    fig.text(x0, 0.088, "déficit (hm³/año)", fontsize=6.2, color=MUTED,
             ha="left", va="top")

    # Muestras de textura y disponibilidad
    ax2 = fig.add_axes([x0 + 0.352, 0.107, 0.120, 0.022])
    ax2.set_xlim(0, 2); ax2.set_ylim(0, 1); ax2.axis("off")
    ax2.add_patch(Rectangle((0.05, 0.12), 0.42, 0.76, facecolor="#DE9A6B",
                            edgecolor="#5A2119", hatch="////", lw=0.0))
    fig.text(x0 + 0.352 + 0.54 * 0.120 / 2, 0.118, "sobreexplotado (107)",
             fontsize=6.2, color=SLATE, ha="left", va="center")

    ax3 = fig.add_axes([x0 + 0.510, 0.107, 0.130, 0.022])
    ax3.set_xlim(0, 2); ax3.set_ylim(0, 1); ax3.axis("off")
    ax3.add_patch(Rectangle((0.05, 0.12), 0.42, 0.76, facecolor=POS,
                            edgecolor="#8FA9BD", lw=0.4))
    fig.text(x0 + 0.510 + 0.54 * 0.130 / 2, 0.118, "con disponibilidad (367)",
             fontsize=6.2, color=SLATE, ha="left", va="center")

    fig.text(x0, 0.066,
             "Cada polígono es un acuífero. El color indica el volumen anual que se extrae "
             "por encima de la disponibilidad; la trama, los que extraen más de lo que recargan.",
             fontsize=6.7, color=MUTED, ha="left", va="top")
    fig.text(x0, 0.048,
             "Sobreexplotado: la extracción supera la recarga. Subexplotado: se extrae menos de lo que "
             "se recarga, pero no queda volumen disponible tras las descargas comprometidas y las concesiones.",
             fontsize=6.3, color=MUTED, ha="left", va="top", style="italic")


def main():
    os.makedirs("outputs/high_res", exist_ok=True)
    os.makedirs("outputs/gallery", exist_ok=True)

    apply_map_style(bg_color=PAPER, panel_color=OCEAN, text_color=INK)
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]
    plt.rcParams["hatch.linewidth"] = 0.45

    ac, est, stats, top = cargar()
    # Base nacional sin islotes menores a 30 km² (evita puntos sueltos en el océano)
    pais = est.dissolve().explode(index_parts=False)
    pais = gpd.GeoSeries([pais[pais.area / 1e6 >= 30].union_all()], crs=6372)

    fig = plt.figure(figsize=(18, 11.6), dpi=300, facecolor=PAPER)

    # ------------------------------------------------------------------
    # Mapa
    # ------------------------------------------------------------------
    ax = fig.add_axes(MAP)
    ax.set_facecolor(OCEAN)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)

    ax.set_xlim(1_030_000, 4_115_000)
    ax.set_ylim(285_000, 2_420_000)
    ax.set_aspect("equal")

    graticula(ax)
    pais.plot(ax=ax, facecolor=LAND, edgecolor="#162235", lw=0.9, zorder=2)

    con = ac[~ac.sin_disponibilidad]
    sin = ac[ac.sin_disponibilidad]
    con.plot(ax=ax, facecolor=POS, edgecolor="#8FA9BD", lw=0.18, zorder=3)

    sin = sin.assign(clase=pd.cut(sin.deficit_hm3, bins=BINS,
                                  labels=False, include_lowest=True))
    for i, color in enumerate(CLASES):
        sub = sin[sin.clase == i]
        if len(sub):
            sub.plot(ax=ax, facecolor=color, edgecolor=PAPER, lw=0.18,
                     zorder=4)

    sobre = sin[sin.sobrexplotado]
    sobre.plot(ax=ax, facecolor="none", edgecolor="#5A2119",
               hatch="/////", lw=0.0, zorder=5, alpha=0.5)

    est.boundary.plot(ax=ax, color="#8B8371", lw=0.32, alpha=0.55, zorder=6)

    # Etiquetas de acuíferos
    for clv, (dx, dy, ha, va) in ETIQUETAS.items():
        row = ac[ac.clv == clv]
        if row.empty:
            continue
        p = row.geometry.iloc[0].representative_point()
        nom = NOMBRE_CORTO.get(row.nombre.iloc[0], row.nombre.iloc[0])
        ax.annotate(
            nom, xy=(p.x, p.y), xytext=(dx, dy), textcoords="offset points",
            fontsize=7.2, color=INK, ha=ha, va=va, zorder=30,
            bbox=dict(boxstyle="round,pad=0.24", fc=PAPER, ec="none", alpha=0.9),
            arrowprops=dict(arrowstyle="-", color="#5B4A3A", lw=0.55,
                            shrinkA=1, shrinkB=3),
        )

    # Valle de México: etiqueta en el Pacífico
    clv, texto, xytext, ha = ANOTACION
    row = ac[ac.clv == clv]
    p = row.geometry.iloc[0].representative_point()
    ax.annotate(
        texto, xy=(p.x, p.y), xytext=xytext, textcoords="data",
        fontsize=7.4, color=INK, ha=ha, va="center", zorder=30,
        bbox=dict(boxstyle="round,pad=0.26", fc=PAPER, ec="none", alpha=0.9),
        arrowprops=dict(arrowstyle="-", color="#5B4A3A", lw=0.55,
                        connectionstyle="arc3,rad=0.12", shrinkA=2, shrinkB=4),
    )

    # Geopandas rotula los ejes con las unidades de la proyección: se limpian.
    ax.set_xlabel(""); ax.set_ylabel("")
    escala(ax)

    # Marco doble
    fig.add_artist(Rectangle((X0, Y0), MW, MH, transform=fig.transFigure,
                             fill=False, edgecolor=BORDER, lw=0.9, zorder=100))
    fig.add_artist(Rectangle((X0 + 0.004, Y0 + 0.006), MW - 0.008, MH - 0.012,
                             transform=fig.transFigure, fill=False,
                             edgecolor="#C7D2DE", lw=0.5, zorder=100))

    # ------------------------------------------------------------------
    # Título
    # ------------------------------------------------------------------
    fig.text(0.030, 0.962, "DÍA 26  ·  WATER  ·  #30DAYMAPCHALLENGE 2026",
             fontsize=7.8, color=TERRA, ha="left", va="top", fontweight="bold")
    fig.text(0.028, 0.936, "LA SED DE UN PAÍS", fontsize=47, fontweight="bold",
             color=INK, ha="left", va="top")
    fig.text(0.030, 0.856,
             "Estrés hídrico y sobreexplotación de los 653 acuíferos de México",
             fontsize=13.2, color=SLATE, ha="left", va="top")
    fig.add_artist(Line2D([0.030, 0.635], [0.836, 0.836], color=RULE, lw=0.8))

    panel_diagnostico(fig, stats)
    panel_barras(fig, top)

    fig.add_artist(Line2D([0.640, 0.640], [0.060, 0.878], color=RULE, lw=0.7))

    callout_rio_bravo(fig)
    leyenda(fig)

    # ------------------------------------------------------------------
    # Pie
    # ------------------------------------------------------------------
    caption = map_caption(
        day=26,
        prompt="Water",
        source="CONAGUA / SIGA: disponibilidad media anual de agua subterránea, "
               "653 acuíferos (DOF 09/11/2023); INEGI: catálogo de localidades "
               "AGEEML y población censal 2020",
    )
    fig.text(0.030, 0.016, caption, fontsize=7.2, color=MUTED,
             ha="left", va="bottom", linespacing=1.5)

    out_high = "outputs/high_res/day26_water_sed_de_un_pais.png"
    out_gal = "outputs/gallery/day26_water_sed_de_un_pais.png"
    fig.savefig(out_high, dpi=300, facecolor=PAPER)

    from PIL import Image
    with Image.open(out_high) as im:
        w, h = im.size
        nw = 1800
        im.resize((nw, int(round(h * nw / w))), Image.Resampling.LANCZOS).save(
            out_gal, optimize=True)

    print("Exportado:", out_high, os.path.getsize(out_high))
    print("Exportado:", out_gal, os.path.getsize(out_gal))


if __name__ == "__main__":
    main()
