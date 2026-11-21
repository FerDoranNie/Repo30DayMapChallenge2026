"""
Día 21 — OpenStreetMap
04 — Resumen: tabla final de ciudades y cifras clave para el README.

Autor: Fernando Dorantes Nieto (@FerDoranNie)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed" / "day21"

NOMBRES = {
    "cdmx": "Ciudad de México",
    "guadalajara": "Guadalajara",
    "monterrey": "Monterrey",
    "puebla": "Puebla",
    "merida": "Mérida",
    "queretaro": "Querétaro",
    "leon": "León",
    "tijuana": "Tijuana",
}


def main() -> None:
    filas = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(PROC.glob("*_resumen.json"))]
    df = pd.DataFrame(filas)
    df["nombre"] = df["ciudad"].map(NOMBRES)
    df = df.sort_values("pct_10min", ascending=False)

    df.to_csv(PROC / "resumen_ciudades.csv", index=False)

    print("\n| Ciudad | Área urbana (km²) | ≤5 min | ≤10 min | >15 min | Mediana (min) |")
    print("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for _, r in df.iterrows():
        print(
            f"| {r['nombre']} | {r['area_urbana_km2']:.0f} | {r['pct_5min']:.0f}% | "
            f"{r['pct_10min']:.0f}% | {r['pct_desierto']:.0f}% | {r['min_mediana']:.1f} |"
        )

    total_km2 = df["area_urbana_km2"].sum()
    pond10 = (df["pct_10min"] * df["area_urbana_km2"]).sum() / total_km2
    pond5 = (df["pct_5min"] * df["area_urbana_km2"]).sum() / total_km2
    pond15 = (df["pct_desierto"] * df["area_urbana_km2"]).sum() / total_km2
    print(
        f"\nTotal: {len(df)} ciudades, {total_km2:,.0f} km² de mancha urbana analizada; "
        f"{pond5:.0f}% a ≤5 min, {pond10:.0f}% a ≤10 min, {pond15:.0f}% a >15 min."
    )


if __name__ == "__main__":
    main()
