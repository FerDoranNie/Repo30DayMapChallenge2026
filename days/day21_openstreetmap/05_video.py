"""
Día 21 — OpenStreetMap
05 — Video alterno: recorrido por las ocho ciudades.

Un frame por ciudad con la leyenda de minutos en la esquina superior derecha,
transiciones en fundido y salida en GIF y MP4 (si hay ffmpeg disponible).

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import geopandas as gpd
import h3
import matplotlib as mpl
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from PIL import Image
from shapely import affinity
from shapely.geometry import Polygon

_here = Path(__file__).resolve().parent
ROOT = _here.parents[1]
OUT = ROOT / "outputs" / "gallery"

# reutiliza estilos y cargador del póster
_spec = importlib.util.spec_from_file_location("p3", _here / "03_poster.py")
p3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p3)

# orden del recorrido: la CDMX abre el video
ORDEN = ["cdmx", "monterrey", "guadalajara", "queretaro", "merida", "puebla", "tijuana", "leon"]

FPS = 25
HOLD_S = 3.15
FADE_S = 0.70

W_IN, H_IN, DPI = 10.8, 13.5, 100


def frame_base():
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=p3.CREAM)
    ax = fig.add_axes([0.05, 0.135, 0.90, 0.72])
    return fig, ax


def draw_legend(fig):
    """Leyenda compacta arriba a la derecha, fuera del mapa."""
    bg = fig.add_axes([0.575, 0.884, 0.345, 0.066])
    bg.set_facecolor(p3.CREAM)
    bg.set_xticks([])
    bg.set_yticks([])
    for sp in bg.spines.values():
        sp.set_visible(False)
    bg.set_zorder(40)

    fig.text(0.593, 0.938, "Minutos caminando al área verde más cercana",
             fontsize=7.0, color=p3.SLATE, fontfamily=p3.BODY_FONT, va="top", ha="left",
             zorder=41)
    fig.text(0.905, 0.938, "0 = en el parque · 20 = sin acceso", fontsize=6.0,
             color=p3.MUTED, fontfamily=p3.BODY_FONT, va="top", ha="right", zorder=41)

    cax = fig.add_axes([0.593, 0.893, 0.312, 0.014])
    cax.set_zorder(41)
    cb = mpl.colorbar.ColorbarBase(cax, cmap=p3.CMAP, norm=p3.NORM, orientation="horizontal")
    cb.outline.set_edgecolor(p3.FRAME)
    cb.outline.set_linewidth(0.6)
    cb.set_ticks([0, 5, 10, 15, 20])
    cb.ax.tick_params(labelsize=6.2, colors=p3.SLATE, length=2, width=0.5, pad=1)


def dibujar(ax, data, slug):
    boundary = data["boundary"]
    hgdf = data["hexes"]
    admin = data.get("admin")

    ax.clear()
    ax.set_facecolor(p3.PANEL)
    for sp in ax.spines.values():
        sp.set_color(p3.FRAME)
        sp.set_linewidth(1.0)

    if admin is not None and len(admin):
        fuera = admin[~admin["interno"]]
        dentro = admin[admin["interno"]]
        if len(fuera):
            fuera.boundary.plot(ax=ax, color="#AEBCCB", linewidth=0.55, zorder=0.6)
    boundary.plot(ax=ax, facecolor=p3.LAND, edgecolor="none", zorder=1)

    verts = [np.asarray(g.exterior.coords) / 1000.0 for g in hgdf.geometry]
    vals = hgdf["minutos"].to_numpy()
    ax.add_collection(
        PolyCollection(verts, facecolors=p3.CMAP(p3.NORM(vals)), edgecolors="none",
                       zorder=3, rasterized=True)
    )

    if admin is not None and len(admin) and len(dentro) > 1:
        dentro.boundary.plot(ax=ax, color="#20303F", linewidth=1.3, alpha=0.45, zorder=5)
        dentro.boundary.plot(ax=ax, color=p3.CREAM, linewidth=0.8, alpha=0.95, zorder=5.1)
    boundary.boundary.plot(ax=ax, color="#5D7089", linewidth=1.2, zorder=6)

    minx, miny, maxx, maxy = hgdf.total_bounds / 1000.0
    padx = (maxx - minx) * 0.03 + 0.6
    pady = (maxy - miny) * 0.03 + 0.6
    ax.set_xlim(minx - padx, maxx + padx)
    ax.set_ylim(miny - pady, maxy + pady)
    ax.set_aspect("equal")

    # ajusta el marco al formato de cada ciudad para no dejar franjas vacías
    dx = (maxx - minx) + 2 * padx
    dy = (maxy - miny) + 2 * pady
    ar = dy / dx
    w_in = 0.90 * W_IN
    h_in = w_in * ar
    if h_in > 0.72 * H_IN:
        h_in = 0.72 * H_IN
        w_in = h_in / ar
    ax.set_position([0.05 + (0.90 - w_in / W_IN) / 2, 0.14 + (0.705 - h_in / H_IN) / 2,
                     w_in / W_IN, h_in / H_IN])

    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(left=False, bottom=False, labelleft=False, labelright=False,
                   labeltop=False, labelbottom=False)

    # nombres de alcaldías / municipios vecinos
    if admin is not None and len(admin):
        etiqueta_dentro = len(dentro) > 1
        x0l, x1l = ax.get_xlim()
        y0l, y1l = ax.get_ylim()
        mx, my = (x1l - x0l) * 0.08, (y1l - y0l) * 0.08
        for _, r in admin.iterrows():
            interno = bool(r["interno"])
            if interno and not etiqueta_dentro:
                continue
            if r["area_km2"] < (20 if interno else 60):
                continue
            pt = r.geometry.representative_point()
            if not (x0l + mx < pt.x < x1l - mx and y0l + my < pt.y < y1l - my):
                continue
            ax.text(pt.x, pt.y, p3.abreviar(r["nombre"]), ha="center", va="center",
                    fontsize=6.8 if interno else 7.6,
                    color=p3.CREAM if interno else "#5D7089",
                    fontfamily=p3.BODY_FONT, zorder=21, clip_on=True,
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="#16232F")] if interno
                    else [pe.withStroke(linewidth=1.7, foreground=p3.CREAM)])

    # escala gráfica
    x0, y0 = minx - padx * 0.3, miny - pady * 0.42
    ax.plot([x0, x0 + 5], [y0, y0], color=p3.CREAM, lw=4.6, solid_capstyle="butt", zorder=19)
    ax.plot([x0, x0 + 5], [y0, y0], color=p3.INK, lw=2.4, solid_capstyle="butt", zorder=20)
    for xx in (x0, x0 + 5):
        ax.plot([xx, xx], [y0 - 0.5, y0 + 0.5], color=p3.INK, lw=1.1, zorder=20)
    ax.text(x0 + 2.5, y0 + 0.85, "5 km", ha="center", va="bottom", fontsize=6.4,
            color=p3.INK, fontfamily=p3.BODY_FONT, zorder=20,
            path_effects=[pe.withStroke(linewidth=2.2, foreground=p3.CREAM)])


def textos(fig, slug, res, idx, total):
    textos_previos = getattr(fig, "_dyn_texts", [])
    for t in textos_previos:
        t.remove()

    nuevos = []
    nuevos.append(fig.text(0.07, 0.955, "DÍA 21 · OPENSTREETMAP", fontsize=8.4, color=p3.MUTED,
                           fontfamily=p3.BODY_FONT, fontweight="bold", va="top", ha="left"))
    nuevos.append(fig.text(0.07, 0.935, "OASIS URBANOS", fontsize=15, color=p3.INK,
                           fontfamily=p3.TITLE_FONT, fontweight="bold", va="top", ha="left"))
    nuevos.append(fig.text(0.07, 0.902, p3.CITY_NAMES.get(slug, slug).upper(), fontsize=30,
                           color=p3.INK, fontfamily=p3.TITLE_FONT, fontweight="bold",
                           va="top", ha="left"))
    nuevos.append(fig.text(0.07, 0.868,
                           f"{res['pct_10min']:.0f}% de la mancha urbana a ≤10 minutos caminando",
                           fontsize=10.5, color=p3.SLATE, fontfamily=p3.BODY_FONT,
                           va="top", ha="left"))
    nuevos.append(fig.text(0.93, 0.868,
                           f"{res['pct_desierto']:.0f}% en desierto verde (>15 min)  ·  "
                           f"mediana {res['min_mediana']:.1f} min",
                           fontsize=8.4, color=p3.MUTED, fontfamily=p3.BODY_FONT,
                           va="top", ha="right"))
    nuevos.append(fig.text(0.93, 0.955, f"{idx}/{total}", fontsize=8.4, color=p3.MUTED,
                           fontfamily=p3.BODY_FONT, va="top", ha="right"))
    nuevos.append(fig.text(0.07, 0.105,
                           "#30DayMapChallenge 2026 · Datos: OpenStreetMap contributors (ODbL) · "
                           "Gráfico: Fernando Dorantes Nieto (@FerDoranNie)",
                           fontsize=7.0, color=p3.SLATE, fontfamily=p3.BODY_FONT,
                           va="top", ha="left"))
    nuevos.append(fig.text(0.07, 0.083,
                           "Tiempo caminando al área verde más cercana sobre la red peatonal de OSM · "
                           "hexágonos H3 de ~0.74 km² · 4.8 km/h",
                           fontsize=6.4, color=p3.MUTED, fontfamily=p3.BODY_FONT,
                           va="top", ha="left"))
    fig._dyn_texts = nuevos


def render_frames():
    bounds = gpd.read_file(p3.RAW / "boundaries.gpkg").to_crs(4326)
    fig, ax = frame_base()
    draw_legend(fig)

    frames = []
    for i, slug in enumerate(ORDEN, start=1):
        data = p3.load_city(slug, bounds)
        if data is None:
            continue
        dibujar(ax, data, slug)
        textos(fig, slug, data["resumen"], i, len(ORDEN))
        fig.canvas.draw()
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
        frames.append(img)
        print(f"  frame {i}/{len(ORDEN)}: {slug}", flush=True)
    plt.close(fig)
    return frames


def barrido(a: Image.Image, b: Image.Image, pos: float, hueco: int = 70) -> Image.Image:
    """Cortina de papel que barre de izquierda a derecha: la ciudad nueva entra limpia."""
    ancho = a.size[0]
    x = np.arange(ancho)[None, :, None].astype(np.float32)
    arrA = np.asarray(a, dtype=np.float32)
    arrB = np.asarray(b, dtype=np.float32)
    crema = np.array(mpl.colors.to_rgb(p3.CREAM), dtype=np.float32).reshape(1, 1, 3) * 255.0

    t1 = np.clip((pos - hueco - x) / 6.0 + 0.5, 0.0, 1.0)  # 1 = ciudad nueva
    t2 = np.clip((pos - x) / 6.0 + 0.5, 0.0, 1.0)          # 1 = ya pasó la cortina
    out = arrA * (1 - t2) + (arrB * t1 + crema * (t2 - t1))
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main() -> None:
    frames = render_frames()
    if not frames:
        raise SystemExit("Sin frames")

    hold = max(1, int(HOLD_S * FPS))
    fade = max(1, int(FADE_S * FPS))
    ancho = frames[0].size[0]

    # cada ciudad se sostiene y luego entra la siguiente con un barrido suave
    seq = []
    for i, img in enumerate(frames):
        seq.extend([img] * hold)
        if i < len(frames) - 1:
            for k in range(1, fade + 1):
                pos = (k / (fade + 1)) * (ancho + 140) - 70
                seq.append(barrido(img, frames[i + 1], pos))

    # GIF: paleta global y fotogramas alternos, para que no parpadee ni pese de más
    gif_seq = seq[::2]
    base_pal = gif_seq[0].quantize(colors=255, method=Image.MEDIANCUT)
    gif_frames = [f.quantize(palette=base_pal, dither=Image.Dither.NONE) for f in gif_seq]
    gif_path = OUT / "day21_openstreetmap_ciudades.gif"
    gif_frames[0].save(gif_path, save_all=True, append_images=gif_frames[1:],
                       duration=int(2000 / FPS), loop=0, optimize=True)
    print(f"GIF -> {gif_path} ({gif_path.stat().st_size/1e6:.1f} MB, {len(gif_frames)} frames)")

    mp4_path = OUT / "day21_openstreetmap_ciudades.mp4"
    try:
        import imageio.v2 as imageio

        with imageio.get_writer(mp4_path, fps=FPS, codec="libx264", quality=8,
                                macro_block_size=None) as writer:
            for img in seq:
                writer.append_data(np.asarray(img))
        print(f"MP4 -> {mp4_path} ({mp4_path.stat().st_size/1e6:.1f} MB, {len(seq)/FPS:.1f} s)")
    except Exception as exc:  # noqa: BLE001
        print(f"  aviso: MP4 no disponible ({type(exc).__name__}: {str(exc)[:80]})")


if __name__ == "__main__":
    main()
