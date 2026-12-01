"""
Día 30 — Pen & Paper: Si el Metro del mundo pasara por la CDMX
Genera el póster estático estilo cuaderno de campo / pluma y tinta
en alta resolución (outputs/high_res/) y galería (outputs/gallery/).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib.gridspec as gridspec
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Polygon as MplPolygon
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "processed" / "day30_metros_aeqd.json"
HIGH_RES = ROOT / "outputs" / "high_res" / "day30_pen_and_paper_metros_cdmx.png"
GALLERY = ROOT / "outputs" / "gallery" / "day30_pen_and_paper_metros_cdmx.png"

BG_PAPER = "#F7F4EB"
PANEL_PAPER = "#FBF9F2"
GRID_INK = "#DDD6C5"
BORDER_INK = "#94A3B8"
DARK_INK = "#0F172A"
MID_INK = "#334155"
SUB_INK = "#475569"
URBAN_FILL = "#E5DFD0"
CDMX_EDGE = "#64748B"


def jitter_line(pts: np.ndarray, amp_km: float = 0.08, seed: int = 0) -> np.ndarray:
    """Agrega una micro-irregularidad orgánica de trazo a mano (pluma sobre papel)."""
    if len(pts) < 2:
        return pts
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, amp_km, size=pts.shape)
    noise[0] = 0.0
    noise[-1] = 0.0
    return pts + noise


def to_km_segments(lines: list, jitter_amp: float = 0.0) -> list[np.ndarray]:
    segs = []
    for idx, line in enumerate(lines):
        arr = np.asarray(line, dtype=float) / 1000.0
        if len(arr) >= 2:
            if jitter_amp > 0:
                arr = jitter_line(arr, amp_km=jitter_amp, seed=idx + 17)
            segs.append(arr)
    return segs


def draw_paper_grid(ax, extent_km: float, step_km: float = 20.0) -> None:
    ticks = np.arange(-extent_km, extent_km + 0.1, step_km)
    for t in ticks:
        ax.axhline(t, color=GRID_INK, lw=0.45, zorder=0)
        ax.axvline(t, color=GRID_INK, lw=0.45, zorder=0)


def draw_cdmx_base(ax, urban_polys, cdmx_polys, cdmx_segs, is_hero: bool = False) -> None:
    for poly in urban_polys:
        arr = np.asarray(poly, dtype=float) / 1000.0
        ax.add_patch(
            MplPolygon(
                arr,
                closed=True,
                facecolor=URBAN_FILL,
                edgecolor="#CFC7B4",
                linewidth=0.35 if not is_hero else 0.55,
                alpha=0.85,
                zorder=1,
            )
        )
    for poly in cdmx_polys:
        arr = np.asarray(poly, dtype=float) / 1000.0
        ax.add_patch(
            MplPolygon(
                arr,
                closed=True,
                facecolor="none",
                edgecolor=CDMX_EDGE,
                linewidth=0.75 if not is_hero else 1.15,
                linestyle=(0, (3, 2)),
                alpha=0.85,
                zorder=2,
            )
        )

    # Red del Metro CDMX como referencia
    if is_hero:
        lc_cdmx = LineCollection(
            cdmx_segs, colors="#E65100", linewidths=1.55, alpha=0.95, capstyle="round", zorder=5
        )
    else:
        lc_cdmx = LineCollection(
            cdmx_segs, colors="#94A3B8", linewidths=0.85, alpha=0.55, capstyle="round", zorder=3
        )
    ax.add_collection(lc_cdmx)


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    cities = data["cities"]
    cdmx = next(c for c in cities if c["slug"] == "cdmx")
    world = [c for c in cities if c["slug"] != "cdmx"]
    # Ordenar de mayor a menor longitud oficial para lectura narrativa clara
    world.sort(key=lambda c: c["official_km"], reverse=True)

    urban_polys = data["urban_footprint"]
    cdmx_polys = data["cdmx_boundary"]
    landmarks = data["landmarks"]
    cdmx_segs = to_km_segments(cdmx["lines"], jitter_amp=0.05)

    plt.rcParams.update({
        "figure.facecolor": BG_PAPER,
        "savefig.facecolor": BG_PAPER,
        "font.family": "DejaVu Sans",
        "text.color": DARK_INK,
    })

    fig = plt.figure(figsize=(18.5, 9.8), dpi=300)

    # Cabecera editorial
    fig.text(
        0.032, 0.952,
        "DÍA 30 · PEN & PAPER · COMPARACIÓN A ESCALA MÉTRICA REAL 1:1 (PROYECCIÓN AZIMUTAL EQUIDISTANTE)",
        fontsize=9.2, fontweight="bold", color=SUB_INK, family="DejaVu Sans",
    )
    fig.text(
        0.032, 0.904,
        "Si el Metro del mundo pasara por la CDMX",
        fontsize=28, fontweight="bold", color=DARK_INK, family="Georgia",
    )
    fig.text(
        0.032, 0.870,
        "Las 10 grandes redes de metro del planeta proyectadas a escala exacta sobre el Valle de México "
        "(corazón histórico de cada ciudad alineado al Zócalo) · Estética de libreta de campo y tinta a mano.",
        fontsize=10.8, color=MID_INK, family="DejaVu Sans",
    )
    # Línea separadora de libreta
    fig.lines.append(
        plt.Line2D([0.032, 0.968], [0.854, 0.854], color="#C8BFA8", lw=1.0, transform=fig.transFigure)
    )

    # Layout principal: Izquierda = Panel Héroe (Shanghái vs CDMX sobre Altiplano), Derecha = 2x5 pequeños múltiplos
    outer = gridspec.GridSpec(
        1, 2,
        figure=fig,
        left=0.032, right=0.968, top=0.832, bottom=0.095,
        width_ratios=[1.05, 1.95],
        wspace=0.045,
    )

    # --- PANEL HÉROE (Izquierda) ---
    ax_hero = fig.add_subplot(outer[0, 0])
    ax_hero.set_facecolor(PANEL_PAPER)
    hero_ext = 64.0  # ±64 km (128 x 128 km)
    draw_paper_grid(ax_hero, hero_ext, step_km=10.0)
    draw_cdmx_base(ax_hero, urban_polys, cdmx_polys, cdmx_segs, is_hero=True)

    # Anillos concéntricos de distancia desde el Zócalo
    for r_km, label_ang in [(15, 42), (35, 42), (55, 42)]:
        circ = Circle(
            (0, 0), r_km,
            facecolor="none", edgecolor="#94A3B8",
            linewidth=0.75, linestyle=(0, (4, 4)), alpha=0.8, zorder=2,
        )
        ax_hero.add_patch(circ)
        rad = math.radians(label_ang)
        ax_hero.text(
            r_km * math.cos(rad), r_km * math.sin(rad),
            f"{r_km} km",
            fontsize=7.3, color=SUB_INK, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.16", fc=PANEL_PAPER, ec="none", alpha=0.85),
            zorder=8,
        )

    # Superponer Shanghái (mayor expansión radial) y Londres (referencia clásica)
    shanghai = next(c for c in world if c["slug"] == "shanghai")
    sh_segs = to_km_segments(shanghai["lines"], jitter_amp=0.10)
    lc_sh = LineCollection(
        sh_segs,
        colors=shanghai["color"],
        linewidths=1.25,
        alpha=0.88,
        capstyle="round",
        zorder=4,
    )
    lc_sh.set_path_effects([pe.Stroke(linewidth=2.2, foreground=PANEL_PAPER, alpha=0.55), pe.Normal()])
    ax_hero.add_collection(lc_sh)

    # Marcar Zócalo y referencias del Valle / Altiplano
    for lm in landmarks:
        x_km, y_km = lm["x"] / 1000.0, lm["y"] / 1000.0
        if abs(x_km) > hero_ext - 4 or abs(y_km) > hero_ext - 4:
            continue
        if lm["name"] == "Zócalo":
            ax_hero.scatter([0], [0], s=38, color=DARK_INK, edgecolor=PANEL_PAPER, lw=1.1, zorder=9)
            ax_hero.annotate(
                "Zócalo (0 km)",
                xy=(0, 0), xytext=(15.5, 19.5),
                fontsize=7.8, fontweight="bold", color=DARK_INK,
                arrowprops=dict(arrowstyle="-", color=DARK_INK, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.22", fc=PANEL_PAPER, ec="#C8BFA8", lw=0.6, alpha=0.95),
                zorder=10,
            )
        elif lm["tier"] == 1:
            ax_hero.scatter([x_km], [y_km], s=18, color=DARK_INK, marker="D", zorder=8)
            if lm["name"] == "Cuernavaca":
                ax_hero.text(
                    x_km + 2.5, y_km - 0.5,
                    f"{lm['name']} ({lm['dist_km']:.0f} km)",
                    fontsize=7.4, fontweight="bold", color=MID_INK, ha="left", va="center",
                    path_effects=[pe.withStroke(linewidth=2.5, foreground=PANEL_PAPER)],
                    zorder=9,
                )
            else:
                dy = -4.2 if y_km < 0 else 2.6
                ha = "left" if x_km < -35 else ("right" if x_km > 35 else "center")
                ax_hero.text(
                    x_km, y_km + dy,
                    f"{lm['name']} ({lm['dist_km']:.0f} km)",
                    fontsize=7.4, fontweight="bold", color=MID_INK, ha=ha,
                    path_effects=[pe.withStroke(linewidth=2.5, foreground=PANEL_PAPER)],
                    zorder=9,
                )
        else:
            if lm["name"] in ("AIFA", "Teotihuacán", "Texcoco", "Xochimilco", "Santa Fe", "Amecameca"):
                ax_hero.scatter([x_km], [y_km], s=9, color=SUB_INK, zorder=7)
                ax_hero.text(
                    x_km + 1.4, y_km + 1.2, lm["name"],
                    fontsize=6.5, color=SUB_INK,
                    path_effects=[pe.withStroke(linewidth=2.0, foreground=PANEL_PAPER)],
                    zorder=8,
                )

    # Cartela explicativa dentro del panel héroe
    ax_hero.text(
        -hero_ext + 2.5, hero_ext - 3.0,
        "ESCALA DE COMPARACIÓN · SHANGHÁI SOBRE EL VALLE DE MÉXICO",
        fontsize=8.0, fontweight="bold", color=DARK_INK, va="top",
        bbox=dict(boxstyle="square,pad=0.35", fc=BG_PAPER, ec="#C8BFA8", lw=0.7),
        zorder=10,
    )
    from matplotlib.lines import Line2D
    legend_handles = [
        Line2D([0], [0], color=shanghai["color"], lw=2.2, label="Metro Shanghái (831 km · r=67.1 km)"),
        Line2D([0], [0], color="#E65100", lw=2.2, label="Metro CDMX (226.5 km · referencia)"),
        Line2D([0], [0], color=CDMX_EDGE, lw=1.1, ls=(0, (3, 2)), label="Contorno CDMX · Mancha urbana ZMVM"),
    ]
    leg = ax_hero.legend(
        handles=legend_handles,
        loc="lower left",
        frameon=True,
        facecolor=BG_PAPER,
        edgecolor="#C8BFA8",
        framealpha=0.96,
        fontsize=7.2,
        handlelength=1.8,
        borderpad=0.55,
    )
    leg.set_zorder(10)

    ax_hero.set_xlim(-hero_ext, hero_ext)
    ax_hero.set_ylim(-hero_ext, hero_ext)
    ax_hero.set_aspect("equal")
    ax_hero.set_xticks([])
    ax_hero.set_yticks([])
    for spine in ax_hero.spines.values():
        spine.set_edgecolor(BORDER_INK)
        spine.set_linewidth(1.0)

    # Barra de escala gráfica en el panel héroe (20 km)
    sx0, sy0 = hero_ext - 24.0, -hero_ext + 5.5
    ax_hero.plot([sx0, sx0 + 20.0], [sy0, sy0], color=DARK_INK, lw=1.8, zorder=10)
    ax_hero.plot([sx0, sx0], [sy0 - 1.1, sy0 + 1.1], color=DARK_INK, lw=1.2, zorder=10)
    ax_hero.plot([sx0 + 20.0, sx0 + 20.0], [sy0 - 1.1, sy0 + 1.1], color=DARK_INK, lw=1.2, zorder=10)
    ax_hero.text(sx0 + 10.0, sy0 + 1.8, "20 km", fontsize=7.2, fontweight="bold", ha="center", zorder=10)

    # --- PEQUEÑOS MÚLTIPLOS (Derecha: 2 filas x 5 columnas = 10 ciudades) ---
    inner = gridspec.GridSpecFromSubplotSpec(
        2, 5, subplot_spec=outer[0, 1], hspace=0.14, wspace=0.09
    )
    sm_ext = 52.0  # Ventana idéntica 104 x 104 km en los 10 paneles

    for idx, city in enumerate(world):
        r, c = divmod(idx, 5)
        ax = fig.add_subplot(inner[r, c])
        ax.set_facecolor(PANEL_PAPER)
        draw_paper_grid(ax, sm_ext, step_km=20.0)
        draw_cdmx_base(ax, urban_polys, cdmx_polys, cdmx_segs, is_hero=False)

        # Círculo sutil de 25 km de referencia
        ax.add_patch(
            Circle((0, 0), 25.0, facecolor="none", edgecolor="#CBD5E1", lw=0.55, ls=":", zorder=2)
        )

        # Red de la ciudad en tinta propia
        segs = to_km_segments(city["lines"], jitter_amp=0.12)
        lc = LineCollection(
            segs, colors=city["color"], linewidths=1.05, alpha=0.92, capstyle="round", zorder=5
        )
        ax.add_collection(lc)
        ax.scatter([0], [0], s=10, color=DARK_INK, zorder=6)

        ratio = city["official_km"] / cdmx["official_km"]
        ax.set_title(
            f"{city['name']} ({city['country']})",
            fontsize=8.6, fontweight="bold", color=DARK_INK, pad=12, loc="left", family="Georgia",
        )
        ax.text(
            0.0, 1.02,
            f"{city['official_km']:.0f} km · {ratio:.1f}× CDMX · r={city['metrics']['max_radius_km']:.0f} km",
            transform=ax.transAxes, fontsize=6.7, color=city["color"], fontweight="bold", va="bottom",
        )

        # Pequeña insignia de estaciones en esquina inferior
        ax.text(
            0.97, 0.03,
            f"{city['official_stations']} est. · {city['year']}",
            transform=ax.transAxes, fontsize=6.2, color=SUB_INK, ha="right", va="bottom",
            bbox=dict(boxstyle="square,pad=0.18", fc=PANEL_PAPER, ec="none", alpha=0.82),
            zorder=7,
        )

        ax.set_xlim(-sm_ext, sm_ext)
        ax.set_ylim(-sm_ext, sm_ext)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor(BORDER_INK)
            spine.set_linewidth(0.75)

    # Pie de figura editorial
    fig.lines.append(
        plt.Line2D([0.032, 0.968], [0.064, 0.064], color="#C8BFA8", lw=0.8, transform=fig.transFigure)
    )
    fig.text(
        0.032, 0.038,
        "#30DayMapChallenge 2026 | Día 30: Pen & paper — Versión interactiva disponible en days/day30_pen_and_paper/index.html (arrastra, rota y dibuja tu propia línea a mano)",
        fontsize=8.3, fontweight="bold", color=DARK_INK,
    )
    fig.text(
        0.032, 0.017,
        "Datos: OpenStreetMap (Overpass API, railway=subway) y registros oficiales de longitud por sistema · "
        "Nota: Los 10 paneles comparten exactamente la misma escala (104 × 104 km) centrada en el Zócalo de CDMX.",
        fontsize=7.6, color=SUB_INK,
    )
    fig.text(
        0.968, 0.024,
        "Fernando Dorantes Nieto (@FerDoranNie)",
        fontsize=8.5, fontweight="bold", color=MID_INK, ha="right", family="Georgia",
    )

    HIGH_RES.parent.mkdir(parents=True, exist_ok=True)
    GALLERY.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(HIGH_RES, dpi=300, facecolor=BG_PAPER)
    plt.close(fig)

    # Versión ligera optimizada para la galería del README
    img = Image.open(HIGH_RES)
    img.thumbnail((1800, 1200), Image.Resampling.LANCZOS)
    img.save(GALLERY, optimize=True)
    print(f"Póster alta resolución: {HIGH_RES} ({HIGH_RES.stat().st_size // 1024} KB)")
    print(f"Póster galería:         {GALLERY} ({GALLERY.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
