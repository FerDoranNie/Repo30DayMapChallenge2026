"""
Día 25 — Is this a map?
"México en 46 crestas": el relieve del país dibujado como una cordillera.
Cada cresta es un paralelo (0.4°); su altura, la altitud a lo largo de esa
latitud. Apiladas de norte a sur, las siluetas componen el mapa del país sin
fronteras ni costas: sólo el relieve.

Genera:
    outputs/high_res/day25_is_this_a_map_crestas.png
    outputs/gallery/day25_is_this_a_map_crestas.png
"""

import os
import json
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter1d, gaussian_filter

sys.path.insert(0, os.path.abspath("utils"))
from theme_map2026 import apply_map_style, map_caption

# ----------------------------------------------------------------------------
# Parámetros de la pieza
# ----------------------------------------------------------------------------
STEP = 0.4          # separación entre crestas (grados de latitud)
HIGHLIGHT_LAT = 19.3  # cresta que se resalta (Eje Neovolcánico)
H_MAX = 1.85        # altura máxima de una cresta (grados de latitud)
POWER = 0.62        # compresión no lineal de la altitud
FAR = "#8FA6BD"     # color de las crestas lejanas (norte)
NEAR = "#22324A"    # color de las crestas cercanas (sur)
INK = "#16202E"     # tinta de las líneas
PAPER = "#F7F4EB"
TERRA = "#A9562F"
N_CRESTAS = len(np.arange(14.7 + STEP / 2, 32.85, STEP))


def segs(mask):
    """Índices (inicio, fin) de los tramos contiguos verdaderos de una máscara."""
    idx = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return idx.reshape(-1, 2)


def load_data():
    z = np.load("data/processed/day25/mex_elev_grid.npz")
    with open("data/processed/day25/summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)
    return z["lon"], z["lat"], z["elev"], z["mask"], summary


def draw_graticule(ax):
    for lon in range(-115, -85, 5):
        ax.plot([lon, lon], [13.5, 33.6], color="#C9C0AE", lw=0.45,
                ls=(0, (1, 2.2)), alpha=0.5, zorder=1)
        ax.text(lon, 13.58, f"{abs(lon)}°O", ha="center", va="bottom",
                fontsize=6.2, color="#948A78", zorder=2)
    for la in range(15, 35, 5):
        ax.plot([-118.4, -85.6], [la, la], color="#C9C0AE", lw=0.45,
                ls=(0, (1, 2.2)), alpha=0.5, zorder=1)
        ax.text(-118.3, la, f"{la}°N", ha="left", va="center",
                fontsize=6.2, color="#948A78", zorder=2)


def draw_ridges(ax, lon, lat, elev, step, hmax, power):
    xs = lon[::3]
    lats = np.arange(14.7 + step / 2, 32.85, step)
    n = len(lats)
    far, near = np.array(to_rgb(FAR)), np.array(to_rgb(NEAR))

    for i, la in enumerate(lats):
        j = int(np.argmin(np.abs(lat - la)))
        prof = gaussian_filter1d(elev[j, ::3].astype(float), sigma=0.7)
        h = (np.clip(prof, 0, None) / 5483.0) ** power * hmax
        land = prof > 2
        t = 1.0 - i / (n - 1)          # 1 = sur (cerca), 0 = norte (lejos)
        col = far + (near - far) * t
        z = 10 + i
        for a, b in segs(land):
            if b - a < 3:
                continue
            ax.fill_between(xs[a:b], la, la + h[a:b], color=col,
                            alpha=0.36, lw=0, zorder=z)
            ax.plot(xs[a:b], la + h[a:b], color=INK, lw=0.42,
                    alpha=0.30 + 0.55 * t, zorder=z + 1, solid_capstyle="round")
        # cumbres por encima de 4,000 m: un punto de nieve
        if land.any() and prof.max() > 4000:
            k = int(np.argmax(np.where(land, prof, 0)))
            if land[k]:
                ax.plot(xs[k], la + h[k], marker="o", ms=3.2, mfc="#FBF7EC",
                        mec=INK, mew=0.55, zorder=z + 2)
    return xs, lats


def draw_labels(ax):
    """Provincias fisiográficas: cartuchos discretos sobre el propio relieve."""
    style = dict(fontsize=7.9, color="#1E2A38", fontweight="bold",
                 ha="center", va="center", zorder=60,
                 bbox=dict(boxstyle="round,pad=0.26", facecolor=PAPER,
                           edgecolor="none", alpha=0.88))

    labels = [
        ("Península de Baja California", -113.9, 29.6, -54),
        ("Sierra Madre Occidental", -107.2, 27.9, 0),
        ("Sierra Madre Oriental", -99.0, 24.8, 0),
        ("Eje Neovolcánico Transversal", -101.4, 20.6, 0),
        ("Sierra Madre del Sur", -96.6, 17.9, 0),
        ("Península de Yucatán", -88.3, 21.5, 0),
    ]
    for text, x, y, rot in labels:
        ax.text(x, y, text, rotation=rot, rotation_mode="anchor", **style)


def draw_inset(fig, lon, lat, elev, mask, step):
    """Mapa convencional (sombreado) con las líneas de corte de las crestas."""
    ax = fig.add_axes([0.035, 0.085, 0.215, 0.175])
    ax.set_facecolor("#DCE6F2")

    e = gaussian_filter(elev, 1.2)
    dy, dx = np.gradient(e, 1110.0)
    slope = np.pi / 2 - np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    az, alt = np.radians(315.0), np.radians(40.0)
    shade = (np.sin(alt) * np.sin(slope)
             + np.cos(alt) * np.cos(slope) * np.cos(az - aspect))
    shade = np.clip(shade, 0, 1) ** 0.85

    base = np.array(to_rgb("#C3D0DE"))
    dark = np.array(to_rgb("#7C8FA3"))
    rgba = np.zeros((*e.shape, 4))
    rgba[..., :3] = np.clip(base[None, None, :] * (1 - 0.55 * shade[..., None])
                            + dark[None, None, :] * (0.55 * shade[..., None]), 0, 1)
    rgba[..., 3] = mask.astype(float)
    ax.imshow(rgba, extent=[lon.min(), lon.max(), lat.min(), lat.max()],
              origin="lower", interpolation="bilinear", zorder=2)

    lats = np.arange(14.7 + step / 2, 32.85, step)
    for la in lats:
        ax.axhline(la, color=TERRA, lw=0.20, alpha=0.45, zorder=3)
    ax.axhspan(lats[9] - step / 2, lats[9] + step / 2, color=TERRA, alpha=0.32, zorder=4)
    ax.axhline(lats[9], color=TERRA, lw=0.6, alpha=0.85, zorder=5)

    for la in (15, 20, 25, 30):
        ax.text(lon.min() + 0.6, la, f"{la}°", fontsize=5.6, color="#5B6674",
                ha="left", va="center", zorder=6)

    ax.set_xlim(lon.min(), lon.max())
    ax.set_ylim(lat.min(), lat.max())
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#94A3B8"); s.set_linewidth(0.7)

    fig.text(0.035, 0.272, "EL MISMO PAÍS, CORTADO EN FRANJAS",
             fontsize=6.4, fontweight="bold", color="#0F172A", ha="left", va="bottom")
    fig.text(0.035, 0.2655,
             f"{len(lats)} líneas = {len(lats)} crestas · la marcada, el Eje Neovolcánico",
             fontsize=6.0, color="#475569", ha="left", va="top")


def main():
    os.makedirs("outputs/high_res", exist_ok=True)
    os.makedirs("outputs/gallery", exist_ok=True)

    apply_map_style(bg_color=PAPER, panel_color=PAPER, text_color="#0F172A")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]

    lon, lat, elev, mask, summary = load_data()

    fig = plt.figure(figsize=(18, 11.6), dpi=300, facecolor=PAPER)
    ax = fig.add_axes([0.015, 0.055, 0.97, 0.925])
    ax.set_facecolor(PAPER)
    ax.set_xlim(-118.4, -85.6)
    ax.set_ylim(13.5, 33.6)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)

    draw_graticule(ax)
    xs, lats = draw_ridges(ax, lon, lat, elev, STEP, H_MAX, POWER)

    fig.add_artist(Rectangle((0.015, 0.055), 0.97, 0.925, transform=fig.transFigure,
                             fill=False, edgecolor="#94A3B8", lw=0.9, zorder=100))

    draw_labels(ax)

    # ------------------------------------------------------------------
    # Título en el vacío del noreste (sobre territorio estadounidense)
    # ------------------------------------------------------------------
    ax.text(-99.3, 33.35, "¿ESTO ES UN MAPA?", fontsize=41, fontweight="bold",
            color="#0F172A", ha="left", va="top", zorder=70, alpha=0.96)
    ax.text(
        -99.3, 31.9,
        f"México en {N_CRESTAS} crestas: cada perfil es el relieve a lo largo de un paralelo.\n"
        f"Apiladas de norte a sur, las {N_CRESTAS} siluetas dibujan el país sin una sola frontera.",
        fontsize=11.4, color="#334155", ha="left", va="top", linespacing=1.45, zorder=70,
    )
    ax.text(-99.3, 30.7, "sí, es un mapa — sólo que se lee como una cordillera",
            fontsize=9.6, color=TERRA, ha="left", va="top",
            style="italic", zorder=70)

    # ------------------------------------------------------------------
    # Bloque de lectura en el vacío del Golfo de México
    # ------------------------------------------------------------------
    ax.text(-94.3, 29.9, "CÓMO LEERLO", fontsize=8.0, fontweight="bold",
            color=TERRA, ha="left", va="top", zorder=70)
    ax.text(
        -94.3, 29.45,
        "Cada cresta es un paralelo: su perfil, la altitud a lo largo\n"
        "de esa latitud. La altura está comprimida para que quepan los\n"
        "5.483 m del Pico de Orizaba; el color ordena la profundidad\n"
        "—el norte queda lejos, el sur al frente—. El mar es el papel:\n"
        "la costa no se dibuja, emerge del relieve.",
        fontsize=7.3, color="#334155", ha="left", va="top", linespacing=1.55, zorder=70,
    )
    ax.text(
        -94.3, 27.55,
        "Los puntos de nieve marcan las cumbres que superan los 4.000 m:\n"
        "el Eje Neovolcánico, la Malinche y el Cofre de Perote.",
        fontsize=6.9, color="#5B6674", ha="left", va="top", linespacing=1.5, zorder=70,
        style="italic",
    )

    # ------------------------------------------------------------------
    # Leyenda de la perspectiva aérea y ficha técnica
    # ------------------------------------------------------------------
    gax = fig.add_axes([0.728, 0.616, 0.232, 0.0105])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    rgb = np.array(to_rgb(FAR))[None, None, :] * (1 - grad[..., None]) \
        + np.array(to_rgb(NEAR))[None, None, :] * grad[..., None]
    gax.imshow(rgb, aspect="auto", extent=[0, 1, 0, 1])
    gax.set_xticks([]); gax.set_yticks([])
    for s in gax.spines.values():
        s.set_visible(False)

    fig.text(0.728, 0.633, "PERSPECTIVA AÉREA", fontsize=6.0, fontweight="bold",
             color=TERRA, ha="left", va="bottom")
    fig.text(0.728, 0.610, "lejos · norte", fontsize=6.2, color="#475569",
             ha="left", va="top")
    fig.text(0.960, 0.610, "cerca · sur", fontsize=6.2, color="#475569",
             ha="right", va="top")

    total_samples = len(lats) * len(xs)
    fig.text(
        0.728, 0.578,
        f"{len(lats)} crestas · {total_samples:,} muestras de altitud\n"
        f"malla de 0.01° (~1,1 km) · altitud máx. {summary['max_elev_m']:,.0f} m",
        fontsize=6.9, color="#5B6674", ha="left", va="top", linespacing=1.5,
    )

    # ------------------------------------------------------------------
    # Inset y pie
    # ------------------------------------------------------------------
    draw_inset(fig, lon, lat, elev, mask, STEP)

    caption = map_caption(
        day=25,
        prompt="Is this a map?",
        source="AWS Terrain Tiles / Mapzen (DEM Terrarium, ~1 km) — SRTM, 3DEP y ETOPO; "
               "límites estatales: Natural Earth / INEGI",
    )
    fig.text(0.30, 0.020, caption, fontsize=8.2, color="#475569", ha="left", va="bottom")

    out_high = "outputs/high_res/day25_is_this_a_map_crestas.png"
    out_gal = "outputs/gallery/day25_is_this_a_map_crestas.png"
    fig.savefig(out_high, dpi=300, facecolor=PAPER)

    from PIL import Image
    with Image.open(out_high) as im:
        w, h = im.size
        new_w = 1800
        im.resize((new_w, int(round(h * new_w / w))), Image.Resampling.LANCZOS).save(
            out_gal, optimize=True)

    print("Exportado:", out_high, os.path.getsize(out_high))
    print("Exportado:", out_gal, os.path.getsize(out_gal))


if __name__ == "__main__":
    main()


