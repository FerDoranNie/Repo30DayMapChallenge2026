"""
Guía de color de la lámina del Día 30 (#30DayMapChallenge 2026).
Tarjeta A5 horizontal con la paleta sugerida y notas de trabajo.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "high_res"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#0F172A"
MID = "#475569"
SOFT = "#64748B"
PAPER = "#F7F4EB"

F_TITLE = FontProperties(fname=r"C:\Windows\Fonts\segoeprb.ttf")
F_HAND = FontProperties(fname=r"C:\Windows\Fonts\segoepr.ttf")

MM = 1 / 25.4
W, H = 210.0, 148.0

PALETTE = [
    ("1", "Fondo del valle", "< 2 300 m", "#E7D3A8", "ocre amarillo claro"),
    ("2", "Lomeríos", "2 300 – 2 600 m", "#C9C08A", "verde oliva"),
    ("3", "Sierra", "2 600 – 2 900 m", "#8FA26B", "verde hoja"),
    ("4", "Cumbres", "> 2 900 m", "#71808C", "gris azulado"),
    ("5", "Agua", "lagunas y presas", "#7FA9CC", "azul ultramar claro"),
]
ACCENTS = [
    ("Ruta", "#A63A2E", "rojo carmín"),
    ("Paradas", "#E2A63B", "amarillo cadmio"),
]


def build():
    fig = plt.figure(figsize=(W * MM, H * MM))
    fig.patch.set_facecolor(PAPER)

    fig.text(0.055, 0.895, "Guía de color", fontsize=20, color=INK,
             fontproperties=F_TITLE, va="center")
    fig.text(0.055, 0.815,
             "Cuaderno de campo del Valle de México  ·  lámina del Día 30",
             fontsize=8, color=MID, fontproperties=F_HAND, va="center")
    fig.text(0.945, 0.895, "#30DayMapChallenge 2026", fontsize=6.5,
             color=SOFT, fontproperties=F_HAND, va="center", ha="right")

    fig.add_artist(plt.Line2D([0.055, 0.945], [0.775, 0.775], color=INK, lw=0.8))

    # --- paleta principal
    x0, y0 = 0.055, 0.735
    w, h, gap = 0.134, 0.235, 0.016
    for i, (num, name, rng, hexcol, pencil) in enumerate(PALETTE):
        x = x0 + i * (w + gap)
        fig.add_artist(Rectangle((x, y0 - h), w, h, transform=fig.transFigure,
                                 facecolor=hexcol, edgecolor=INK, linewidth=0.7))
        fig.text(x + 0.012, y0 - 0.035, num, fontsize=11, color=INK,
                 fontproperties=F_TITLE)
        fig.text(x + 0.002, y0 - h - 0.032, name, fontsize=7.2, color=INK,
                 fontproperties=F_TITLE, va="center")
        fig.text(x + 0.002, y0 - h - 0.062, rng, fontsize=5.6, color=MID,
                 fontproperties=F_HAND, va="center")
        fig.text(x + 0.002, y0 - h - 0.088, f"lápiz: {pencil}", fontsize=5.2,
                 color=SOFT, fontproperties=F_HAND, va="center")
        fig.text(x + 0.002, y0 - h - 0.112, hexcol.upper(), fontsize=4.6,
                 color=SOFT, fontproperties=F_HAND, va="center")

    # --- acentos
    ax0 = 0.055 + 5 * (w + gap) + 0.022
    fig.text(ax0, y0 + 0.012, "Acentos", fontsize=6.4, color=INK,
             fontproperties=F_TITLE, va="center")
    for j, (name, hexcol, pencil) in enumerate(ACCENTS):
        y = y0 - 0.06 - j * 0.085
        fig.add_artist(Rectangle((ax0, y - 0.026), 0.030, 0.045,
                                 transform=fig.transFigure, facecolor=hexcol,
                                 edgecolor=INK, linewidth=0.6))
        fig.text(ax0 + 0.048, y + 0.006, name, fontsize=6.2, color=INK,
                 fontproperties=F_HAND, va="center")
        fig.text(ax0 + 0.048, y - 0.020, pencil, fontsize=5.0, color=SOFT,
                 fontproperties=F_HAND, va="center")

    # --- notas
    nota_y = 0.175
    fig.add_artist(plt.Line2D([0.055, 0.945], [nota_y + 0.075, nota_y + 0.075],
                              color=INK, lw=0.5))
    notes = [
        "1 · Imprime en papel de 180–250 g/m²; si puedes, en láser: el toner no se corre con el lápiz.",
        "2 · Empieza por las zonas grandes (1 y 2) con poca presión y ve construyendo en capas.",
        "3 · Deja el agua y las paradas para el final, con la punta bien afilada.",
        "4 · Reserva el blanco del papel en las cumbres más altas: ahí no hay bosque ni pasto, hay nieve y roca.",
    ]
    for k, line in enumerate(notes):
        fig.text(0.055, nota_y + 0.020 - k * 0.026, line, fontsize=5.4,
                 color=MID, fontproperties=F_HAND, va="center")

    fig.text(0.945, 0.035,
             "Fernando Dorantes Nieto (@FerDoranNie)  ·  #30DayMapChallenge 2026 · Día 30: Pen & paper",
             fontsize=4.8, color=SOFT, fontproperties=F_HAND, ha="right")

    fig.add_artist(Rectangle((0.03, 0.03), 0.94, 0.94, transform=fig.transFigure,
                             facecolor="none", edgecolor="#94A3B8", linewidth=0.7))

    fig.savefig(OUT / "day30_pen_and_paper_guia_color.png", dpi=300)
    fig.savefig(OUT / "day30_pen_and_paper_guia_color.pdf")
    fig.savefig(ROOT / "days" / "day30_pen_and_paper" / "guia_color_preview.png", dpi=140)
    plt.close(fig)
    print("ok guía de color")


if __name__ == "__main__":
    build()
