"""
Día 30 — Pen & paper (#30DayMapChallenge 2026)
Lámina base para imprimir y colorear a mano:
"Cuaderno de campo — Ruta de aves del Valle de México".

Genera:
  outputs/high_res/day30_pen_and_paper_base.pdf   (vectorial, A4 exacto, para imprimir)
  outputs/high_res/day30_pen_and_paper_base.png   (300 dpi, previsualización)

Solo tinta: sin rellenos de color, para que el color lo ponga el lápiz.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, Rectangle
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.transforms import Affine2D
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

# ----------------------------------------------------------------------------- rutas
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "day30"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs" / "high_res"
OUT.mkdir(parents=True, exist_ok=True)

DEM_PATH = PROC / "day15_dem_30m.tif"
DAYS = ROOT / "days" / "day30_pen_and_paper"

# ----------------------------------------------------------------------------- estilo
INK = "#141414"
MID = "#565656"
FAINT = "#9C9C9C"
PAPER = "#FFFFFF"

F_TITLE = FontProperties(fname=r"C:\Windows\Fonts\segoeprb.ttf")
F_HAND = FontProperties(fname=r"C:\Windows\Fonts\segoepr.ttf")

MM = 1 / 25.4
PAGE_W, PAGE_H = 210.0, 297.0

BANDS = [2300, 2600, 2900]
CONTOUR_MINOR = 200
CONTOUR_INDEX = 500

TR = Transformer.from_crs("EPSG:4326", "EPSG:6372", always_xy=True)


def ty(y_mm: float) -> float:
    return 1.0 - y_mm / PAGE_H


def tx(x_mm: float) -> float:
    return x_mm / PAGE_W


# ----------------------------------------------------------------------------- datos
def load_dem():
    with rasterio.open(DEM_PATH) as src:
        z = src.read(1).astype("float32")
        b = src.bounds
        t = src.transform
    z[z < -100] = np.nan
    cols = np.arange(z.shape[1])
    rows = np.arange(z.shape[0])
    xs = t.c + t.a * (cols + 0.5)
    ys = t.f + t.e * (rows + 0.5)
    return z, xs, ys, b


def _geoms_from_element(el):
    tags = el.get("tags", {})
    if el["type"] == "way":
        g = el.get("geometry")
        if not g or len(g) < 4:
            return []
        ring = [(p["lon"], p["lat"]) for p in g]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        try:
            return [Polygon(ring)]
        except Exception:  # noqa: BLE001
            return []
    if el["type"] == "relation" and tags.get("type") == "multipolygon":
        outers, inners = [], []
        for m in el.get("members", []):
            g = m.get("geometry")
            if not g or len(g) < 2:
                continue
            ls = LineString([(p["lon"], p["lat"]) for p in g])
            (inners if m.get("role") == "inner" else outers).append(ls)
        if not outers:
            return []
        shells = list(polygonize(unary_union(outers)))
        if not shells:
            return []
        geom = unary_union(shells)
        if inners:
            holes = list(polygonize(unary_union(inners)))
            if holes:
                geom = geom.difference(unary_union(holes))
        return [geom]
    return []


def _lines_from_element(el):
    if el["type"] == "way":
        g = el.get("geometry")
        if not g or len(g) < 2:
            return []
        return [LineString([(p["lon"], p["lat"]) for p in g])]
    return []


def load_osm(name: str, kind: str = "poly", crs: str = "EPSG:6372"):
    path = RAW / f"{name}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    geoms = []
    parser = _geoms_from_element if kind == "poly" else _lines_from_element
    for el in data.get("elements", []):
        geoms.extend(parser(el))
    geoms = [g for g in geoms if not g.is_empty]
    if not geoms:
        return None
    out = gpd.GeoDataFrame(geometry=geoms, crs="EPSG:4326").to_crs(crs)
    if kind == "poly":
        out["geometry"] = out.make_valid()
        out = out.explode(index_parts=False)
        out = out[out.geom_type == "Polygon"]
    out["geometry"] = out.simplify(40)
    out = out[~out.is_empty]
    out["area_km2"] = out.area / 1e6
    out["length_km"] = out.length / 1e3
    return out


# ----------------------------------------------------------------------------- contenido
STOPS = [
    ("Sierra de Guadalupe", 19.5745, -99.0790, "6:10 · matorral"),
    ("Cerro de la Estrella", 19.3430, -99.0860, "9:00 · eucalipto"),
    ("Humedal de Tláhuac", 19.2700, -98.9960, "11:30 · garzas"),
    ("Xochimilco", 19.2600, -99.1030, "13:00 · canales"),
    ("Cumbres del Ajusco", 19.2080, -99.2580, "17:00 · oyamel"),
    ("Desierto de los Leones", 19.3130, -99.3110, "día 2 · niebla"),
    ("Bosque de Tlalpan", 19.2960, -99.2030, "día 2 · paseriformes"),
    ("Chapultepec", 19.4100, -99.1900, "cierre · migrantes"),
]

GEO_LABELS = [
    ("SIERRA DE GUADALUPE", 19.6060, -99.0700, 0, 4.0),
    ("SIERRA DEL AJUSCO", 19.1820, -99.3000, 0, 4.0),
    ("EX VASO DE TEXCOCO", 19.4980, -98.9450, 0, 4.0),
    ("VALLE DE MÉXICO", 19.4750, -99.0620, 0, 5.4),
]


# ----------------------------------------------------------------------------- curvas
def smooth_dem(zz, sigma: float = 4.0):
    fill = np.where(np.isnan(zz), np.nanmin(zz), zz)
    return gaussian_filter(fill, sigma=sigma)


def _seg_len(seg) -> float:
    d = np.diff(seg, axis=0)
    return float(np.hypot(d[:, 0], d[:, 1]).sum())


def draw_contours(ax, X, Y, Z, levels, color, lw, min_len=2000.0,
                  sketch=False, zorder=1, dashes=None, label=False,
                  center=None):
    cs = ax.contour(X, Y, Z, levels=levels, colors=[color], linewidths=lw)
    allsegs = [[seg.copy() for seg in per] for per in cs.allsegs]
    segs = [seg for per in allsegs for seg in per
            if len(seg) > 2 and _seg_len(seg) >= min_len]
    cs.remove()
    lc = LineCollection(segs, colors=color, linewidths=lw,
                        capstyle="round", joinstyle="round", zorder=zorder)
    if dashes:
        lc.set_linestyle((0, dashes))
    if sketch:
        lc.set_sketch_params(scale=1.8, length=90.0, randomness=2.0)
    ax.add_collection(lc)

    if label:
        anchors = {2300: (19.400, -98.990), 2600: (19.300, -98.940),
                   2900: (19.215, -99.340)}
        _cx, _cy = TR.transform(anchors[levels[0]][1], anchors[levels[0]][0]) if levels[0] in anchors else (0, 0)
        xmin, xmax = float(np.min(X)), float(np.max(X))
        ymin, ymax = float(np.min(Y)), float(np.max(Y))
        xw, yh = xmax - xmin, ymax - ymin
        for lev, per in zip(levels, allsegs):
            if lev in anchors:
                cx, cy = TR.transform(anchors[lev][1], anchors[lev][0])
            else:
                cx = 0.5 * (xmin + xmax)
                cy = 0.5 * (ymin + ymax)
            best, best_d = None, None
            for seg in per:
                if len(seg) < 3 or _seg_len(seg) < min_len:
                    continue
                m = ((seg[:, 0] > xmin + 0.04 * xw) & (seg[:, 0] < xmax - 0.04 * xw)
                     & (seg[:, 1] > ymin + 0.04 * yh) & (seg[:, 1] < ymax - 0.04 * yh))
                idx = np.flatnonzero(m)
                if not len(idx):
                    continue
                d = (seg[idx, 0] - cx) ** 2 + (seg[idx, 1] - cy) ** 2
                if best_d is None or d.min() < best_d:
                    best_d, best = d.min(), (seg, int(idx[int(np.argmin(d))]))
            if best is None:
                continue
            seg, i = best
            x, y = seg[i]
            i0, i1 = max(i - 6, 0), min(i + 6, len(seg) - 1)
            dx, dy = seg[i1] - seg[i0]
            ang = np.degrees(np.arctan2(dy, dx))
            if ang > 90:
                ang -= 180
            elif ang < -90:
                ang += 180
            ax.text(x, y, f"{int(lev):,} m".replace(",", " "), fontsize=4.6,
                    color=color, rotation=ang, rotation_mode="anchor",
                    ha="center", va="center", zorder=zorder + 0.5,
                    fontproperties=F_HAND,
                    path_effects=[pe.withStroke(linewidth=1.8, foreground=PAPER)])
    return lc


def catmull_rom(pts: np.ndarray, n: int = 40) -> np.ndarray:
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        t = np.linspace(0, 1, n)[:, None]
        out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.vstack(out)


# ----------------------------------------------------------------------------- figura
def build(blank: bool = False):
    z, xs, ys, b = load_dem()
    zz = z[::2, ::2]
    xxs, yys = xs[::2], ys[::2]

    inset = 1500.0
    x0, x1 = b.left + inset, b.right - inset
    y0, y1 = b.bottom + inset, b.top - inset
    view_w, view_h = x1 - x0, y1 - y0

    fig = plt.figure(figsize=(PAGE_W * MM, PAGE_H * MM))
    fig.patch.set_facecolor(PAPER)

    map_w = 174.0
    map_h = map_w * view_h / view_w
    map_top = 44.0
    ax = fig.add_axes([tx((PAGE_W - map_w) / 2), ty(map_top + map_h),
                       map_w / PAGE_W, map_h / PAGE_H])
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(INK)
        s.set_linewidth(0.9)
    ax.set_facecolor(PAPER)

    zmin, zmax = float(np.nanmin(zz)), float(np.nanmax(zz))
    lo = int(np.floor(zmin / CONTOUR_MINOR) * CONTOUR_MINOR)
    hi = int(np.ceil(zmax / CONTOUR_MINOR) * CONTOUR_MINOR)
    minor = [lv for lv in range(lo, hi + 1, CONTOUR_MINOR) if lv not in BANDS]
    index = [lv for lv in minor if lv % CONTOUR_INDEX == 0]

    zs = smooth_dem(zz)
    draw_contours(ax, xxs, yys, zs, minor, color="#7E7E7E", lw=0.42,
                  min_len=2500, sketch=True)
    draw_contours(ax, xxs, yys, zs, BANDS, color=INK, lw=1.35,
                  min_len=1500, sketch=True, label=True, center=(0.5 * (x0 + x1), 0.5 * (y0 + y1)))

    water = load_osm("agua")
    if water is not None:
        big_w = water[water.area_km2 > 5.0].nlargest(5, "area_km2").copy()
        # sin huecos: los anillos interiores (chinampas, islotes) se vuelven ruido
        big_w["geometry"] = [
            Polygon(g.exterior) if g.geom_type == "Polygon" else g
            for g in big_w.simplify(30).geometry
        ]
        big_w.plot(ax=ax, facecolor="none", edgecolor=INK,
                   linewidth=1.0, zorder=4)

    rivers = load_osm("rios", kind="line")
    if rivers is not None:
        rivers = rivers.nlargest(35, "length_km")
        rivers.plot(ax=ax, color="#8A8A8A", linewidth=0.35, zorder=4)

    # --- ruta
    pts = np.array([[s[2], s[1]] for s in STOPS])
    px, py = TR.transform(pts[:, 0], pts[:, 1])
    curve = catmull_rom(np.column_stack([px, py]))
    ax.plot(curve[:, 0], curve[:, 1], color=INK, linewidth=1.5,
            linestyle=(0, (1.5, 2.1)), dash_capstyle="round", zorder=6)

    # --- paradas
    for i, (name, lat, lon, note) in enumerate(STOPS, start=1):
        cx, cy = TR.transform(lon, lat)
        ax.add_patch(Circle((cx, cy), 1300.0, facecolor=PAPER, edgecolor=INK,
                            linewidth=1.4, zorder=7))
        ax.text(cx, cy - 40, str(i), ha="center", va="center", fontsize=7.6,
                color=INK, fontproperties=F_TITLE, zorder=8)

    halo = [pe.withStroke(linewidth=2.2, foreground=PAPER)]
    for txt, lat, lon, rot, size in GEO_LABELS:
        gx, gy = TR.transform(lon, lat)
        ax.text(gx, gy, " ".join(txt), ha="center", va="center", rotation=rot,
                fontsize=size, color="#8E8E8E", zorder=5,
                fontproperties=F_HAND, path_effects=halo)

    _compass_rose(ax)
    _scale_bar(ax, x0, y0, x1, y1)
    _field_note(ax, x1, y0)
    _stamp(ax)
    ax.set_xlabel("")
    ax.set_ylabel("")

    # --- encabezado
    if blank:
        _cartouche_blank(fig)
    else:
        fig.text(tx(PAGE_W / 2), ty(22), "Cuaderno de campo", ha="center", va="center",
                 fontsize=24, color=INK, fontproperties=F_TITLE)
        fig.text(tx(PAGE_W / 2), ty(31.5),
                 "R U T A   D E   A V E S   D E L   V A L L E   D E   M É X I C O",
                 ha="center", va="center", fontsize=7.2, color=MID, fontproperties=F_HAND)
        fig.add_artist(plt.Line2D([tx(16), tx(194)], [ty(37.0)] * 2, color=INK,
                                  linewidth=0.9, transform=fig.transFigure))

    if blank:
        _legend_blank(fig, top_mm=map_top + map_h + 8.0)
    else:
        _legend(fig, top_mm=map_top + map_h + 8.0)
    _itinerary(fig, top_mm=map_top + map_h + 8.0)

    base = map_top + map_h + 49.0
    fig.text(tx(PAGE_W / 2), ty(base),
             "#30DayMapChallenge 2026  ·  Día 30: Pen & paper  ·  "
             "Datos: DEM 30 m y OpenStreetMap",
             ha="center", va="center", fontsize=4.8, color=MID, fontproperties=F_HAND)
    fig.text(tx(PAGE_W / 2), ty(base + 4.4),
             "Fernando Dorantes Nieto (@FerDoranNie)  ·  lámina base para colorear a mano",
             ha="center", va="center", fontsize=4.8, color=MID, fontproperties=F_HAND)

    fig.add_artist(Rectangle((tx(9), ty(PAGE_H - 9)), (PAGE_W - 18) / PAGE_W,
                             (PAGE_H - 18) / PAGE_H, transform=fig.transFigure,
                             facecolor="none", edgecolor=INK, linewidth=0.7))

    suffix = "_espacios" if blank else ""
    pdf = OUT / f"day30_pen_and_paper_base{suffix}.pdf"
    png = OUT / f"day30_pen_and_paper_base{suffix}.png"
    fig.savefig(pdf)
    fig.savefig(png, dpi=300)
    fig.savefig(DAYS / f"preview{suffix}.png", dpi=170)
    plt.close(fig)
    print("ok:", pdf.name, png.name)


# ----------------------------------------------------------------------------- adornos
def _compass_rose(ax):
    """Rosa de los vientos de ocho puntas, dibujada a mano."""
    cx, cy = 0.905, 0.885
    r = 0.062
    tr = ax.transAxes
    R, r2 = r, r * 0.34
    for k in range(8):
        ang = np.deg2rad(90 - k * 45)
        rr = R if k % 2 == 0 else R * 0.66
        tip = (cx + rr * np.cos(ang), cy + rr * np.sin(ang))
        side = np.deg2rad(90 - k * 45 + 22.5)
        p1 = (cx + r2 * np.cos(side), cy + r2 * np.sin(side))
        side2 = np.deg2rad(90 - k * 45 - 22.5)
        p2 = (cx + r2 * np.cos(side2), cy + r2 * np.sin(side2))
        ax.add_patch(MplPolygon([p1, tip, (cx, cy)], closed=False,
                                transform=tr, facecolor=INK, edgecolor=INK,
                                linewidth=0.4, zorder=10))
        ax.add_patch(MplPolygon([p2, tip, (cx, cy)], closed=False,
                                transform=tr, facecolor=PAPER, edgecolor=INK,
                                linewidth=0.4, zorder=10))
    ax.add_patch(Circle((cx, cy), 0.006, transform=tr, facecolor=INK,
                        edgecolor=INK, zorder=11))
    ax.text(cx, cy + R + 0.028, "N", ha="center", va="center", transform=tr,
            fontsize=6.4, color=INK, fontproperties=F_TITLE, zorder=11)


def _scale_bar(ax, x0, y0, x1, y1):
    sx = x0 + 0.045 * (x1 - x0)
    sy = y0 + 0.045 * (y1 - y0)
    seg = 5000.0
    h = 0.006 * (y1 - y0)
    for k in range(2):
        ax.add_patch(Rectangle((sx + k * seg, sy), seg, h,
                               facecolor=INK if k % 2 == 0 else PAPER,
                               edgecolor=INK, linewidth=0.6, zorder=10))
    for k, lab in enumerate(["0", "5", "10 km"]):
        ax.text(sx + k * seg, sy + h * 2.2, lab,
                ha="center" if k < 2 else "left", va="bottom",
                fontsize=4.2, color=INK, fontproperties=F_HAND, zorder=10)


def _field_note(ax, x1, y0):
    ax.text(x1 - 0.02 * (x1 - ax.get_xlim()[0]), y0 + 0.062 * (ax.get_ylim()[1] - y0),
            "8 °C  ·  viento N  ·  visibilidad 12 km",
            ha="right", va="bottom", fontsize=4.2, color=MID,
            fontproperties=F_HAND, zorder=10)


def _stamp(ax):
    cx, cy = 0.800, 0.135
    ang = -7.0
    tr = Affine2D().rotate_deg_around(cx, cy, ang) + ax.transAxes
    ax.add_patch(Rectangle((cx - 0.085, cy - 0.045), 0.17, 0.09, transform=tr,
                           facecolor=PAPER, edgecolor=INK, linewidth=0.7, zorder=12))
    ax.add_patch(Rectangle((cx - 0.078, cy - 0.038), 0.156, 0.076, transform=tr,
                           facecolor="none", edgecolor=INK, linewidth=0.4, zorder=12))
    ax.text(cx, cy + 0.017, "30 · XI · 2026", transform=tr, rotation=ang,
            ha="center", va="center", fontsize=6.2, color=INK,
            fontproperties=F_TITLE, zorder=13)
    ax.text(cx, cy - 0.011, "Valle de México", transform=tr, rotation=ang,
            ha="center", va="center", fontsize=4.6, color=MID,
            fontproperties=F_HAND, zorder=13)


def _cartouche_blank(fig):
    """Cartela vacía: dos recuadros y pautas punteadas para escribir el título a mano."""
    guide = "#C4C4C4"
    fig.add_artist(Rectangle((tx(16), ty(36.5)), 178 / PAGE_W, 24.5 / PAGE_H,
                             transform=fig.transFigure, facecolor="none",
                             edgecolor=INK, linewidth=0.9))
    fig.add_artist(Rectangle((tx(18.2), ty(34.3)), 173.6 / PAGE_W, 20.1 / PAGE_H,
                             transform=fig.transFigure, facecolor="none",
                             edgecolor=INK, linewidth=0.35))
    for y, etiqueta in ((21.0, "título"), (30.2, "subtítulo")):
        fig.add_artist(plt.Line2D([tx(23), tx(187)], [ty(y)] * 2, color=guide,
                                  linewidth=0.45, linestyle=(0, (0.9, 1.9)),
                                  transform=fig.transFigure))
        fig.text(tx(23.5), ty(y - 2.6), etiqueta, fontsize=3.4, color="#E6E6E6",
                 ha="left", va="bottom", fontproperties=F_HAND)


def _legend_blank(fig, top_mm: float):
    """Leyenda vacía: número, línea punteada para el nombre y cuadro para la muestra de color."""
    guide = "#C4C4C4"
    fig.text(tx(16), ty(top_mm), "LEYENDA", fontsize=5.8, color=INK,
             ha="left", va="center", fontproperties=F_TITLE)

    for i in range(5):
        y = top_mm + 6.4 + i * 7.4
        x = 16.0
        fig.add_artist(Rectangle((tx(x), ty(y + 2.4)), 4.8 / PAGE_W, 4.8 / PAGE_H,
                                 transform=fig.transFigure, facecolor="none",
                                 edgecolor=INK, linewidth=0.6))
        if True:
            fig.text(tx(x + 2.4), ty(y), str(i + 1), ha="center", va="center",
                     fontsize=5.2, color=INK, fontproperties=F_TITLE)
        fig.add_artist(plt.Line2D([tx(x + 6.6), tx(x + 48.0)], [ty(y)] * 2, color=guide,
                                  linewidth=0.45, linestyle=(0, (0.9, 1.9)),
                                  transform=fig.transFigure))
        fig.add_artist(Rectangle((tx(x + 50.6), ty(y + 2.4)), 4.8 / PAGE_W, 4.8 / PAGE_H,
                                 transform=fig.transFigure, facecolor="none",
                                 edgecolor=INK, linewidth=0.5))


def _legend(fig, top_mm: float):
    items = [
        ("1", "Fondo del valle", "menos de 2,250 m"),
        ("2", "Lomeríos", "2,250 – 2,500 m"),
        ("3", "Sierra", "2,500 – 2,800 m"),
        ("4", "Cumbres", "más de 2,800 m"),
        ("5", "Agua", "lagunas, presas, ríos"),
    ]
    fig.text(tx(16), ty(top_mm), "CARTA DE COLOR", ha="left", va="center",
             fontsize=5.8, color=INK, fontproperties=F_TITLE)
    for i, (num, name, desc) in enumerate(items):
        y = top_mm + 6.2 + i * 7.4
        fig.add_artist(Rectangle((tx(16), ty(y + 2.4)), 4.8 / PAGE_W, 4.8 / PAGE_H,
                                 transform=fig.transFigure, facecolor="none",
                                 edgecolor=INK, linewidth=0.6))
        fig.text(tx(18.4), ty(y), num, ha="center", va="center", fontsize=5.2,
                 color=INK, fontproperties=F_TITLE)
        fig.text(tx(22.4), ty(y - 1.1), name, ha="left", va="center", fontsize=4.9,
                 color=INK, fontproperties=F_HAND)
        fig.text(tx(22.4), ty(y + 2.2), desc, ha="left", va="center", fontsize=3.9,
                 color=FAINT, fontproperties=F_HAND)


def _itinerary(fig, top_mm: float):
    fig.text(tx(94), ty(top_mm), "ITINERARIO", ha="left", va="center",
             fontsize=5.8, color=INK, fontproperties=F_TITLE)
    fig.text(tx(194), ty(top_mm), "una vuelta a la cuenca en dos días",
             ha="right", va="center", fontsize=4.4, color=FAINT, fontproperties=F_HAND)
    for i, (name, _lat, _lon, note) in enumerate(STOPS):
        col, row = divmod(i, 4)
        x = 94.0 + col * 51.0
        y = top_mm + 6.6 + row * 7.4
        fig.text(tx(x), ty(y), str(i + 1), ha="left", va="center", fontsize=5.2,
                 color=INK, fontproperties=F_TITLE)
        fig.text(tx(x + 3.4), ty(y - 1.0), name, ha="left", va="center", fontsize=4.6,
                 color=INK, fontproperties=F_HAND)
        fig.text(tx(x + 3.4), ty(y + 2.1), note, ha="left", va="center", fontsize=3.7,
                 color=FAINT, fontproperties=F_HAND)


if __name__ == "__main__":
    build()
    build(blank=True)
