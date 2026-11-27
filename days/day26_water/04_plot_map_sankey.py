"""
Día 26 — Water (variante Sankey)
"La sed de un país": mapa completo de los 653 acuíferos a la izquierda y los
diez mayores déficits a la derecha, unidos por flujos cuyo grosor es el
volumen anual en déficit.

Genera:
    outputs/high_res/day26_water_sed_sankey.png
    outputs/gallery/day26_water_sed_sankey.png
"""

import json
import os
import sys

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path

sys.path.insert(0, os.path.abspath("utils"))
from theme_map2026 import apply_map_style, map_caption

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

MAP = [0.022, 0.150, 0.520, 0.558]
X0, Y0, MW, MH = MAP
X_FRAME = X0 + MW

BAR = [0.664, 0.135, 0.308, 0.565]
X_END = 0.661

# Rampa por rank: del déficit mayor (oscuro) al menor (claro)
RANK_COLORS = ["#7C2D22", "#8E3A26", "#A0472B", "#B05430", "#BE6236",
               "#C9724A", "#D4835C", "#DC8F68", "#E39C78", "#E9AA8A"]

NOMBRE_CORTO = {
    "Zona Metropolitana de la Cd. de México": "ZM Cd. de México",
    "Principal-Región Lagunera": "La Laguna",
    "Laguna de Santa María": "Laguna Sta. María",
    "Laguna de Tarabillas": "Laguna Tarabillas",
    "Laguna de Hormigas": "Laguna Hormigas",
    "Laguna la Vieja": "Laguna La Vieja",
}


def cargar():
    ac = gpd.read_file("data/processed/day26/acuiferos.gpkg").to_crs(6372)
    est = gpd.read_file("data/raw/day01/mexico_states.geojson").to_crs(6372)
    with open("data/processed/day26/stats.json", encoding="utf-8") as f:
        stats = json.load(f)
    top = pd.read_csv("data/processed/day26/top_deficit.csv",
                      dtype={"clv": str}).head(10)
    top["clv"] = top["clv"].str.zfill(4)
    top = top.merge(ac[["clv", "geometry"]], on="clv", how="left")
    top = gpd.GeoDataFrame(top, geometry="geometry", crs=ac.crs)
    top["rank"] = np.arange(1, len(top) + 1)
    top["short"] = top["nombre"].map(lambda s: NOMBRE_CORTO.get(s, s))
    return ac, est, stats, top


def graticula(ax):
    from shapely.geometry import LineString
    lineas = [LineString([(lon, 12), (lon, 35)]) for lon in range(-118, -84, 5)]
    lineas += [LineString([(-120, lat), (-84, lat)]) for lat in range(10, 36, 5)]
    g = gpd.GeoSeries(lineas, crs=4326).to_crs(6372)
    for ln in g:
        xs, ys = ln.xy
        ax.plot(xs, ys, color="#B6C7DB", lw=0.35, alpha=0.5, zorder=1)


def escala(ax):
    x1, y, largo = 1_250_000, 400_000, 500_000
    ax.plot([x1, x1 + largo], [y, y], color=INK, lw=1.0, zorder=40,
            solid_capstyle="butt")
    for xx in (x1, x1 + largo):
        ax.plot([xx, xx], [y - 20_000, y + 20_000], color=INK, lw=0.65,
                zorder=40)
    ax.text(x1 + largo / 2, y + 32_000, "500 km", ha="center", va="bottom",
            fontsize=6.2, color=SLATE, zorder=40)


def dibujar_mapa(fig, ac, est, pais, top):
    ax = fig.add_axes(MAP)
    ax.set_facecolor(OCEAN)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlim(1_030_000, 4_115_000)
    ax.set_ylim(285_000, 2_420_000)
    ax.set_aspect("equal")

    graticula(ax)
    pais.plot(ax=ax, facecolor=LAND, edgecolor="#162235", lw=0.85, zorder=2)

    con = ac[~ac.sin_disponibilidad]
    sin = ac[ac.sin_disponibilidad]
    con.plot(ax=ax, facecolor=POS, edgecolor="#8FA9BD", lw=0.16, zorder=3)

    sin = sin.assign(clase=pd.cut(sin.deficit_hm3, bins=BINS,
                                  labels=False, include_lowest=True))
    for i, color in enumerate(CLASES):
        sub = sin[sin.clase == i]
        if len(sub):
            sub.plot(ax=ax, facecolor=color, edgecolor=PAPER, lw=0.15,
                     zorder=4)
    sin[sin.sobrexplotado].plot(ax=ax, facecolor="none", edgecolor="#5A2119",
                                hatch="/////", lw=0.0, zorder=5, alpha=0.5)
    est.boundary.plot(ax=ax, color="#8B8371", lw=0.30, alpha=0.55, zorder=6)
    # contorno de los diez mayores déficits
    top.boundary.plot(ax=ax, color="#2B1A12", lw=0.85, alpha=0.9, zorder=7)

    ax.set_xlabel(""); ax.set_ylabel("")
    escala(ax)

    fig.add_artist(Rectangle((X0, Y0), MW, MH, transform=fig.transFigure,
                             fill=False, edgecolor=BORDER, lw=0.85, zorder=100))
    fig.add_artist(Rectangle((X0 + 0.004, Y0 + 0.005), MW - 0.008, MH - 0.010,
                             transform=fig.transFigure, fill=False,
                             edgecolor="#C7D2DE", lw=0.45, zorder=100))
    return ax


def puertos(fig, ax, top):
    """Columna de puertos numerados en el borde derecho del mapa.

    Cada puerto se conecta con el punto del acuífero mediante una guía fina;
    los puertos se separan verticalmente para que no se encimen.
    """
    inv = fig.transFigure.inverted()
    ys = []
    for _, row in top.iterrows():
        p = row.geometry.representative_point()
        _, y = inv.transform(ax.transData.transform((p.x, p.y)))
        ys.append(y)
    ys = np.array(ys)

    orden = np.argsort(ys)
    gap = 0.0255
    y_port = ys.copy()
    for k in range(1, len(orden)):
        i, j = orden[k], orden[k - 1]
        if y_port[i] - y_port[j] < gap:
            y_port[i] = y_port[j] + gap
    # recentrar y limitar al marco
    y_port += ys.mean() - y_port.mean()
    y_port = np.clip(y_port, Y0 + 0.030, Y0 + MH - 0.030)

    for (_, row), yp in zip(top.iterrows(), y_port):
        p = row.geometry.representative_point()
        _, y0 = inv.transform(ax.transData.transform((p.x, p.y)))
        # punto sobre el acuífero
        xf, _ = inv.transform(ax.transData.transform((p.x, p.y)))
        fig.add_artist(Line2D([xf, X_FRAME + 0.002], [y0, yp],
                              color="#A9562F", lw=1.05, alpha=0.70, zorder=3,
                              ls=(0, (1.3, 1.3))))
        fig.add_artist(Line2D([xf], [y0], marker="o", ms=2.8, color=INK,
                              zorder=4))
        # puerto
        fig.add_artist(Line2D([X_FRAME + 0.002, X_FRAME + 0.002], [yp, yp],
                              marker="o", ms=0, color=TERRA, zorder=4))
        fig.add_artist(plt.Circle((X_FRAME + 0.008, yp), 0.0068,
                                  transform=fig.transFigure, facecolor=INK,
                                  edgecolor=PAPER, lw=1.0, zorder=5))
        fig.text(X_FRAME + 0.008, yp, str(row["rank"]), fontsize=5.9,
                 color=PAPER, ha="center", va="center", fontweight="bold",
                 zorder=6)

    return dict(zip(top["clv"], y_port))


def panel_barras(fig, top):
    fig.text(0.662, 0.728, "LOS DIEZ MAYORES DÉFICITS", fontsize=7.4,
             fontweight="bold", color=TERRA, ha="left", va="bottom")
    fig.text(0.662, 0.716, "volumen anual en déficit (hm³/año)",
             fontsize=6.8, color=MUTED, ha="left", va="top")

    ax = fig.add_axes(BAR)
    ax.set_facecolor("none")
    y = np.arange(len(top))[::-1]
    ax.barh(y, top["deficit_hm3"], color=RANK_COLORS, height=0.50, zorder=3)
    ax.barh(y, top["deficit_hm3"], color="none", edgecolor="#6E2C1C",
            lw=0.40, height=0.50, zorder=4)
    for yy, v, nm, rk in zip(y, top["deficit_hm3"], top["short"], top["rank"]):
        ax.text(v + 8, yy, f"{v:,.0f}", va="center", ha="left", fontsize=6.3,
                color=SLATE, zorder=5)
        ax.text(0, yy + 0.38, f"{rk}   {nm}", va="bottom", ha="left",
                fontsize=6.2, color=INK, zorder=5)
    ax.set_yticks([])
    ax.set_ylim(-0.65, 9.65)
    ax.set_xlim(0, 610)
    ax.tick_params(axis="x", labelsize=5.9, colors=MUTED, length=2, width=0.5)
    ax.grid(axis="x", color=RULE, lw=0.4, alpha=0.7, zorder=0)
    ax.set_axisbelow(True)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.spines["bottom"].set_linewidth(0.6)
    return ax


def ribbon(fig, p0, p1, w, color):
    t = np.linspace(0, 1, 140)
    x0, y0 = p0
    x1, y1 = p1
    c1 = (x0 + 0.42 * (x1 - x0), y0)
    c2 = (x1 - 0.42 * (x1 - x0), y1)
    x = ((1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * c1[0]
         + 3 * (1 - t) * t ** 2 * c2[0] + t ** 3 * x1)
    y = ((1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * c1[1]
         + 3 * (1 - t) * t ** 2 * c2[1] + t ** 3 * y1)
    verts = np.column_stack([np.r_[x, x[::-1]], np.r_[y + w / 2, (y - w / 2)[::-1]]])
    fig.add_artist(PathPatch(Path(verts, closed=True), facecolor=color,
                             edgecolor="none", alpha=0.50, zorder=1.4))


def sankey(fig, axb, top, ports):
    inv = fig.transFigure.inverted()
    dmax = top["deficit_hm3"].max()
    y_axis = np.arange(len(top))[::-1]

    for (_, row), yy in zip(top.iterrows(), y_axis):
        _, yb = inv.transform(axb.transData.transform((0, yy)))
        w = 0.0040 + 0.0140 * (row["deficit_hm3"] / dmax) ** 0.62
        ribbon(fig, (X_FRAME + 0.017, ports[row["clv"]]), (X_END, yb),
               w, RANK_COLORS[int(row["rank"]) - 1])


def stats(fig):
    y = 0.796
    x = 0.025
    fig.text(x, y, "286", fontsize=26, fontweight="bold", color=DEEP,
             ha="left", va="baseline")
    fig.text(x + 0.046, y + 0.002, "de 653", fontsize=9.2, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.017, "acuíferos sin disponibilidad", fontsize=7.2,
             color=SLATE, ha="left", va="top")

    x = 0.214
    fig.text(x, y, "9,316", fontsize=26, fontweight="bold", color=INK,
             ha="left", va="baseline")
    fig.text(x + 0.068, y + 0.002, "hm³/año", fontsize=9.2, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.017, "déficit acumulado de agua subterránea",
             fontsize=7.2, color=SLATE, ha="left", va="top")

    x = 0.408
    fig.text(x, y, "77.6", fontsize=26, fontweight="bold", color=INK,
             ha="left", va="baseline")
    fig.text(x + 0.053, y + 0.002, "millones", fontsize=9.2, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.017, "personas viven sobre esos acuíferos (62%)",
             fontsize=7.2, color=SLATE, ha="left", va="top")

    x = 0.585
    fig.text(x, y, "40%", fontsize=26, fontweight="bold", color=TERRA,
             ha="left", va="baseline")
    fig.text(x + 0.054, y + 0.002, "del déficit", fontsize=9.2, color=MUTED,
             ha="left", va="baseline")
    fig.text(x, y - 0.017, "se concentra en la región Río Bravo",
             fontsize=7.2, color=SLATE, ha="left", va="top")

    fig.add_artist(Line2D([0.025, 0.638], [0.755, 0.755], color=RULE, lw=0.7))


def leyenda(fig):
    x0 = 0.024
    fig.text(x0, 0.130, "SIN DISPONIBILIDAD · 286 ACUÍFEROS", fontsize=6.1,
             fontweight="bold", color=TERRA, ha="left", va="bottom")
    ax = fig.add_axes([x0, 0.104, 0.300, 0.018])
    ax.set_xlim(0, 6); ax.set_ylim(0, 1); ax.axis("off")
    for i, c in enumerate(CLASES):
        ax.add_patch(Rectangle((i + 0.05, 0.10), 0.90, 0.80, facecolor=c,
                               edgecolor="#FFFFFF", lw=0.5))
        fig.text(x0 + (i + 0.5) * 0.300 / 6, 0.098, BIN_LABELS[i],
                 fontsize=5.8, color=MUTED, ha="center", va="top")
    fig.text(x0, 0.086, "déficit (hm³/año)", fontsize=5.8, color=MUTED,
             ha="left", va="top")

    ax2 = fig.add_axes([x0 + 0.320, 0.105, 0.110, 0.020])
    ax2.set_xlim(0, 2); ax2.set_ylim(0, 1); ax2.axis("off")
    ax2.add_patch(Rectangle((0.05, 0.12), 0.42, 0.76, facecolor="#DE9A6B",
                            edgecolor="#5A2119", hatch="////", lw=0.0))
    fig.text(x0 + 0.320 + 0.54 * 0.110 / 2, 0.114, "sobreexplotado (107)",
             fontsize=5.8, color=SLATE, ha="left", va="center")

    ax3 = fig.add_axes([x0 + 0.465, 0.105, 0.120, 0.020])
    ax3.set_xlim(0, 2); ax3.set_ylim(0, 1); ax3.axis("off")
    ax3.add_patch(Rectangle((0.05, 0.12), 0.42, 0.76, facecolor=POS,
                            edgecolor="#8FA9BD", lw=0.4))
    fig.text(x0 + 0.465 + 0.54 * 0.120 / 2, 0.114, "con disponibilidad (367)",
             fontsize=5.8, color=SLATE, ha="left", va="center")

    fig.text(x0, 0.066,
             "Cada polígono es un acuífero. Los círculos numerados del borde derecho señalan los diez "
             "mayores déficits; el flujo que sale de cada uno es su volumen anual en déficit y su tono, el orden del ranking.",
             fontsize=6.4, color=MUTED, ha="left", va="top")


def main():
    os.makedirs("outputs/high_res", exist_ok=True)
    os.makedirs("outputs/gallery", exist_ok=True)

    apply_map_style(bg_color=PAPER, panel_color=OCEAN, text_color=INK)
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]
    plt.rcParams["hatch.linewidth"] = 0.45

    ac, est, stats_data, top = cargar()
    pais = est.dissolve().explode(index_parts=False)
    pais = gpd.GeoSeries([pais[pais.area / 1e6 >= 30].union_all()], crs=6372)

    fig = plt.figure(figsize=(18, 11.6), dpi=300, facecolor=PAPER)

    ax = dibujar_mapa(fig, ac, est, pais, top)
    ports = puertos(fig, ax, top)
    axb = panel_barras(fig, top)
    sankey(fig, axb, top, ports)

    fig.text(0.025, 0.967, "DÍA 26  ·  WATER  ·  #30DAYMAPCHALLENGE 2026",
             fontsize=7.6, color=TERRA, ha="left", va="top", fontweight="bold")
    fig.text(0.023, 0.944, "LA SED DE UN PAÍS", fontsize=43, fontweight="bold",
             color=INK, ha="left", va="top")
    fig.text(0.025, 0.866,
             "Estrés hídrico y sobreexplotación de los 653 acuíferos de México",
             fontsize=12.4, color=SLATE, ha="left", va="top")

    stats(fig)
    leyenda(fig)

    caption = map_caption(
        day=26,
        prompt="Water",
        source="CONAGUA / SIGA: disponibilidad media anual de agua subterránea, "
               "653 acuíferos (DOF 09/11/2023); INEGI: catálogo de localidades "
               "AGEEML y población censal 2020",
    )
    fig.text(0.024, 0.012, caption, fontsize=6.9, color=MUTED,
             ha="left", va="bottom", linespacing=1.5)

    out_high = "outputs/high_res/day26_water_sed_sankey.png"
    out_gal = "outputs/gallery/day26_water_sed_sankey.png"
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
