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
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from shapely import affinity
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

    # límites administrativos (alcaldías en la CDMX, municipios en el resto).
    # La clasificación interno/vecino se hace en metros, antes de pasar todo a km.
    admin = None
    ap = RAW / f"admin_{slug}.geojson"
    if ap.exists():
        try:
            admin = gpd.read_file(ap).to_crs(6372)
            admin = admin[admin.geometry.notna() & ~admin.geometry.is_empty].copy()
            admin["area_km2"] = admin.geometry.area / 1e6
            estudio = boundary.geometry.union_all()
            admin["interno"] = (admin.geometry.intersection(estudio).area / admin.geometry.area) > 0.5
        except Exception:  # noqa: BLE001
            admin = None

    # todo se dibuja en kilómetros para que coincida con la malla H3
    if admin is not None:
        admin["geometry"] = admin.geometry.apply(
            lambda g: affinity.scale(g, 1 / 1000, 1 / 1000, origin=(0, 0))
        )
    boundary = boundary.copy()
    boundary["geometry"] = boundary.geometry.apply(
        lambda g: affinity.scale(g, 1 / 1000, 1 / 1000, origin=(0, 0))
    )

    return {"hexes": hgdf, "boundary": boundary, "resumen": resumen, "admin": admin}


def draw_panel(ax, data, slug):
    boundary = data["boundary"]
    hgdf = data["hexes"]
    admin = data.get("admin")

    ax.set_facecolor(PANEL)
    for sp in ax.spines.values():
        sp.set_color(FRAME)
        sp.set_linewidth(0.9)
        sp.set_zorder(30)

    # municipios/alcaldías vecinas: sólo trazo, para dar contexto metropolitano
    if admin is not None and len(admin):
        fuera = admin[~admin["interno"]]
        dentro = admin[admin["interno"]]
        if len(fuera):
            fuera.boundary.plot(ax=ax, color="#AEBCCB", linewidth=0.5, zorder=0.6)
    boundary.plot(ax=ax, facecolor=LAND, edgecolor="none", zorder=1)

    verts = [np.asarray(g.exterior.coords) / 1000.0 for g in hgdf.geometry]
    vals = hgdf["minutos"].to_numpy()
    pc = PolyCollection(verts, facecolors=CMAP(NORM(vals)), edgecolors="none", zorder=3, rasterized=True)
    ax.add_collection(pc)

    minx, miny, maxx, maxy = hgdf.total_bounds / 1000.0
    padx = (maxx - minx) * 0.025 + 0.5
    pady = (maxy - miny) * 0.025 + 0.5
    ax.set_xlim(minx - padx, maxx + padx)
    ax.set_ylim(miny - pady, maxy + pady)

    # trazo de alcaldías / municipios sobre la trama de hexágonos
    if admin is not None and len(admin):
        if len(dentro) > 1:
            # halo oscuro + línea clara: se lee tanto sobre verde como sobre arena
            dentro.boundary.plot(ax=ax, color="#20303F", linewidth=0.9, alpha=0.45, zorder=5)
            dentro.boundary.plot(ax=ax, color=CREAM, linewidth=0.45, alpha=0.95, zorder=5.1)
        elif len(dentro) == 1:
            dentro.boundary.plot(ax=ax, color="#8FA0B6", linewidth=0.5, alpha=0.8, zorder=5)
    boundary.boundary.plot(ax=ax, color="#5D7089", linewidth=0.9, zorder=6)

    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)

    # nombres de alcaldías (dentro) y municipios vecinos (fuera)
    if admin is not None and len(admin):
        etiqueta_dentro = len(dentro) > 1
        x0l, x1l = ax.get_xlim()
        y0l, y1l = ax.get_ylim()
        mx, my = (x1l - x0l) * 0.07, (y1l - y0l) * 0.07
        for _, r in admin.iterrows():
            interno = bool(r["interno"])
            if r["area_km2"] < (10 if interno else 45):
                continue
            if interno and not etiqueta_dentro:
                continue
            pt = r.geometry.representative_point()
            if not (x0l + mx < pt.x < x1l - mx and y0l + my < pt.y < y1l - my):
                continue
            ax.text(
                pt.x, pt.y, abreviar(r["nombre"]),
                ha="center", va="center",
                fontsize=4.0 if interno else 4.6,
                color=CREAM if interno else "#5D7089",
                fontfamily=BODY_FONT,
                alpha=0.95 if interno else 0.9,
                zorder=21,
                clip_on=True,
                path_effects=[pe.withStroke(linewidth=1.6, foreground="#16232F")] if interno
                else [pe.withStroke(linewidth=1.5, foreground=CREAM)],
            )

    # escala gráfica con halo (se lee sobre cualquier trama)
    x0, y0 = minx - padx * 0.3, miny - pady * 0.42
    ax.plot([x0, x0 + 5], [y0, y0], color=CREAM, lw=4.2, solid_capstyle="butt", zorder=19, alpha=0.9)
    ax.plot([x0, x0 + 5], [y0, y0], color=INK, lw=2.2, solid_capstyle="butt", zorder=20)
    for xx in (x0, x0 + 5):
        ax.plot([xx, xx], [y0 - 0.5, y0 + 0.5], color=CREAM, lw=3.0, zorder=19, alpha=0.9)
        ax.plot([xx, xx], [y0 - 0.5, y0 + 0.5], color=INK, lw=1.0, zorder=20)
    ax.text(x0 + 2.5, y0 + 0.8, "5 km", ha="center", va="bottom", fontsize=5.6,
            color=INK, fontfamily=BODY_FONT, zorder=20,
            path_effects=[pe.withStroke(linewidth=2.0, foreground=CREAM)])


def abreviar(nombre: str) -> str:
    nombre = nombre.replace("Municipio de ", "").replace("Delegación ", "")
    reemplazos = {
        "Álvaro Obregón": "Á. Obregón",
        "Benito Juárez": "B. Juárez",
        "Cuajimalpa de Morelos": "Cuajimalpa",
        "Gustavo A. Madero": "G.A. Madero",
        "Magdalena Contreras": "M. Contreras",
        "Miguel Hidalgo": "M. Hidalgo",
        "Venustiano Carranza": "V. Carranza",
        "San Pedro Garza García": "S.P. Garza García",
        "San Nicolás de los Garza": "S.N. de los Garza",
        "Santiago de Querétaro": "Querétaro",
        "León de los Aldama": "León",
    }
    return reemplazos.get(nombre, nombre.split(" de ")[0] if len(nombre) > 18 else nombre)


def draw_ranking(ax, tabla: pd.DataFrame):
    ax.set_facecolor(CREAM)
    ax.set_xlim(0, 120)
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
    ax_rank = fig.add_axes([0.105, 0.085, 0.44, 0.205])
    draw_ranking(ax_rank, tabla)
    fig.text(0.105, 0.328, "Ranking nacional", fontsize=12, fontweight="bold", color=INK,
             fontfamily=TITLE_FONT, va="bottom", ha="left")
    fig.text(0.105, 0.316, "Porcentaje de la mancha urbana según minutos caminando al área verde más cercana",
             fontsize=7, color=MUTED, fontfamily=BODY_FONT, va="bottom", ha="left")

    # leyenda y cifras clave
    fig.text(0.640, 0.328, "Cómo leer el mapa", fontsize=12, fontweight="bold",
             color=INK, fontfamily=TITLE_FONT, va="bottom", ha="left")
    fig.text(0.640, 0.316, "Cada hexágono (~0.74 km²) resume la mediana de sus nodos de red peatonal",
             fontsize=7, color=MUTED, fontfamily=BODY_FONT, va="bottom", ha="left")
    draw_legend(fig, [0.640, 0.278, 0.300, 0.016])
    fig.text(0.640, 0.258,
             "Verde = oasis urbano (≤10 min)   ·   Ladrillo = desierto verde (>15 min)\n"
             "Pale azul = fuera del tejido urbano analizado   ·   Líneas claras = alcaldías / municipios",
             fontsize=6.4, color=SLATE, fontfamily=BODY_FONT, va="top", linespacing=1.7)

    total_km2 = float(tabla["area_urbana_km2"].sum())
    pond = lambda col: float((tabla[col] * tabla["area_urbana_km2"]).sum() / total_km2)  # noqa: E731
    cifras = [
        ("≤5 min caminando", f"{pond('pct_5min'):.0f}%"),
        ("≤10 min caminando", f"{pond('pct_10min'):.0f}%"),
        ("desierto verde (>15 min)", f"{pond('pct_desierto'):.0f}%"),
    ]
    for i, (etiqueta, valor) in enumerate(cifras):
        x = 0.640 + i * 0.105
        fig.text(x, 0.196, valor, fontsize=17, fontweight="bold", color=INK,
                 fontfamily=TITLE_FONT, va="top", ha="left")
        fig.text(x, 0.168, etiqueta, fontsize=5.9, color=MUTED, fontfamily=BODY_FONT,
                 va="top", ha="left", linespacing=1.4)

    fig.text(0.640, 0.108,
             f"{len(tabla)} ciudades · {total_km2:,.0f} km² de mancha urbana analizada",
             fontsize=6.6, color=SLATE, fontfamily=BODY_FONT, va="top", ha="left")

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

