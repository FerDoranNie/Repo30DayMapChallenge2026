"""
Día 26 — Water
Prepara la capa de los 653 acuíferos de México con su disponibilidad media
anual de agua subterránea (CONAGUA, actualización publicada en el DOF el
09/11/2023) y estima la población que vive sobre ellos a partir del catálogo
de localidades del INEGI (AGEEML, población censal 2020).

Entradas:
    data/raw/day26/acuiferos_conagua.geojson       (653 polígonos, SIGA-CONAGUA)
    data/raw/day26/acuiferos_2023_semarnat.geojson (286 acuíferos sin disponibilidad)
    data/raw/day10/AGEEML_20251141548499.csv       (localidades INEGI)

Salidas:
    data/processed/day26/acuiferos.gpkg
    data/processed/day26/acuiferos_atributos.csv
    data/processed/day26/stats.json
"""

import json
import os
import re
import unicodedata

import geopandas as gpd
import numpy as np
import pandas as pd

RAW = "data/raw/day26"
PROC = "data/processed/day26"
AGEEML = "data/raw/day10/AGEEML_20251141548499.csv"

# 13 regiones hidrológico-administrativas (nombres para despliegue)
RHA_DISPLAY = {
    "LERMA-SANTIAGO-PACIFICO": "Lerma-Santiago-Pacífico",
    "RIO BRAVO": "Río Bravo",
    "PENINSULA DE BAJA CALIFORNIA": "Península de Baja California",
    "CUENCAS CENTRALES DEL NORTE": "Cuencas Centrales del Norte",
    "NOROESTE": "Noroeste",
    "BALSAS": "Balsas",
    "GOLFO NORTE": "Golfo Norte",
    "PACIFICO SUR": "Pacífico Sur",
    "PACIFICO NORTE": "Pacífico Norte",
    "FRONTERA SUR": "Frontera Sur",
    "GOLFO CENTRO": "Golfo Centro",
    "VALLE DE MEXICO": "Valle de México",
    "PENINSULA DE YUCATAN": "Península de Yucatán",
}

# Correcciones puntuales de topónimos en la capa oficial (nombres en mayúsculas)
NOMBRE_FIX = {
    "ZONA METROPOLITANA DE LA CD. DE MEXICO": "Zona Metropolitana de la Cd. de México",
    "LAGUNA DE SANTA MARIA": "Laguna de Santa María",
    "CUAUTITLAN-PACHUCA": "Cuautitlán-Pachuca",
    "PENJAMO-ABASOLO": "Pénjamo-Abasolo",
    "JIMENEZ-CAMARGO": "Jiménez-Camargo",
    "MEOQUI-DELICIAS": "Meoqui-Delicias",
    "PRINCIPAL-REGION LAGUNERA": "Principal-Región Lagunera",
    "VALLE DE SAN JUAN DEL RIO": "Valle de San Juan del Río",
}


def limpiar_nombre(s: str) -> str:
    """Título en español sencillo: mayúsculas -> Tipo Título, respetando siglas."""
    if not isinstance(s, str):
        return s
    s = NOMBRE_FIX.get(s.strip().upper(), s.strip())
    if s.isupper():
        minus = {"DE", "DEL", "LA", "LAS", "LOS", "Y", "EL"}
        partes = []
        for i, w in enumerate(s.split()):
            if w in minus and i > 0:
                partes.append(w.lower())
            elif re.fullmatch(r"[IVX]+", w):        # números romanos de RHA
                partes.append(w)
            elif len(w) <= 3 and w.isalpha() and w in {"CD.", "CD"}:
                partes.append("Cd.")
            else:
                partes.append(w.capitalize())
        s = " ".join(partes)
    return s


def main():
    os.makedirs(PROC, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Geometrías de los 653 acuíferos (SIGA / CONAGUA)
    # ------------------------------------------------------------------
    ac = gpd.read_file(f"{RAW}/acuiferos_conagua.geojson")
    ac = ac.rename(columns={
        "CLV_ACUI": "clv", "NOM_ACUI": "nombre", "NOM_EDO": "estado",
        "NOM_REGION": "rha", "AREA_KM2": "area_km2_oficial",
    })
    ac["nombre"] = ac["nombre"].map(limpiar_nombre)
    ac["rha_display"] = ac["rha"].map(RHA_DISPLAY).fillna(ac["rha"].str.title())
    estado_fix = {
        "Ciudad De México": "Ciudad de México", "Mexico": "México",
        "Nuevo Leon": "Nuevo León", "San Luis Potosi": "San Luis Potosí",
        "Queretaro": "Querétaro", "Michoacan": "Michoacán",
        "Yucatan": "Yucatán", "Nuevo León": "Nuevo León",
    }
    ac["estado"] = ac["estado"].str.title().replace(estado_fix)
    ac = ac[["clv", "nombre", "estado", "rha", "rha_display",
             "area_km2_oficial", "geometry"]]

    # ------------------------------------------------------------------
    # 2. Disponibilidad 2023 (SEMARNAT / CONAGUA): 286 acuíferos sin
    #    disponibilidad. Se une por clave; la geometría sigue siendo la oficial.
    # ------------------------------------------------------------------
    d23 = gpd.read_file(f"{RAW}/acuiferos_2023_semarnat.geojson")
    d23 = d23.rename(columns={
        "clvacuifer": "clv", "r": "recarga", "dnc": "descarga_natural",
        "vcas": "concesionado", "veas": "extraccion",
        "dmanegativ": "disponibilidad", "condicion": "condicion",
    })[["clv", "recarga", "descarga_natural", "concesionado", "extraccion",
        "disponibilidad", "condicion"]]
    d23["disponibilidad"] = d23["disponibilidad"].astype(float)
    d23["deficit_hm3"] = (-d23["disponibilidad"]).clip(lower=0)

    ac = ac.merge(d23, on="clv", how="left")
    ac["sin_disponibilidad"] = ac["disponibilidad"].notna()
    ac["deficit_hm3"] = ac["deficit_hm3"].fillna(0.0)
    ac["sobrexplotado"] = ac["condicion"].eq("SOBREEXPLOTADO")
    ac["ratio_extraccion"] = np.where(
        ac["recarga"] > 0, ac["extraccion"] / ac["recarga"], np.nan)

    # Área en proyección equivalente (México LCC ITRF2008, EPSG:6372)
    ac_ea = ac.to_crs(6372)
    ac["area_km2"] = ac_ea.area / 1e6

    # ------------------------------------------------------------------
    # 3. Población por acuífero (localidades INEGI, censo 2020)
    # ------------------------------------------------------------------
    loc = pd.read_csv(
        AGEEML, encoding="latin-1",
        usecols=["CVEGEO", "CVE_ENT", "NOM_ENT", "NOM_MUN", "NOM_LOC",
                 "AMBITO", "LAT_DECIMAL", "LON_DECIMAL", "POB_TOTAL"],
        low_memory=False,
    )
    loc["pob"] = pd.to_numeric(loc["POB_TOTAL"], errors="coerce")
    loc = loc.dropna(subset=["pob", "LAT_DECIMAL", "LON_DECIMAL"])
    loc = loc[(loc.pob >= 0)
              & loc.LAT_DECIMAL.between(14.0, 33.0)
              & loc.LON_DECIMAL.between(-119.0, -86.0)]

    pts = gpd.GeoDataFrame(
        loc, geometry=gpd.points_from_xy(loc.LON_DECIMAL, loc.LAT_DECIMAL),
        crs=4326)

    j = gpd.sjoin(pts[["pob", "AMBITO", "NOM_LOC", "geometry"]], ac[["clv", "geometry"]],
                  how="inner", predicate="within")
    pob_ac = j.groupby("clv").agg(
        pob_total=("pob", "sum"),
        n_localidades=("pob", "size"),
        pob_urbana=("pob", lambda s: s[j.loc[s.index, "AMBITO"].eq("U")].sum()),
    )
    ac = ac.merge(pob_ac, on="clv", how="left")
    for c in ["pob_total", "n_localidades", "pob_urbana"]:
        ac[c] = ac[c].fillna(0.0)
    ac["n_localidades"] = ac["n_localidades"].astype(int)

    # ------------------------------------------------------------------
    # 4. Estadísticas de la pieza
    # ------------------------------------------------------------------
    sin = ac[ac.sin_disponibilidad]
    con = ac[~ac.sin_disponibilidad]
    stats = {
        "n_acuiferos": int(len(ac)),
        "n_sin_disponibilidad": int(len(sin)),
        "n_con_disponibilidad": int(len(con)),
        "pct_sin_disponibilidad": round(100 * len(sin) / len(ac), 1),
        "n_sobrexplotados": int(ac.sobrexplotado.sum()),
        "n_subexplotados": int((sin.condicion == "SUBEXPLOTADO").sum()),
        "deficit_total_hm3": round(float(sin.deficit_hm3.sum()), 1),
        "area_sin_km2": round(float(sin.area_km2.sum())),
        "area_total_km2": round(float(ac.area_km2.sum())),
        "pct_area_sin": round(100 * sin.area_km2.sum() / ac.area_km2.sum(), 1),
        "pob_total_acuiferos": int(ac.pob_total.sum()),
        "pob_sin_disponibilidad": int(sin.pob_total.sum()),
        "pct_pob_sin": round(100 * sin.pob_total.sum() / ac.pob_total.sum(), 1),
        "recarga_total_hm3": round(float(sin.recarga.sum()), 1),
        "extraccion_total_hm3": round(float(sin.extraccion.sum()), 1),
        "n_estados_afectados": int(sin.estado.nunique()),
        "n_rha_afectadas": int(sin.rha.nunique()),
    }

    # Top 12 por déficit absoluto
    top = (sin.sort_values("deficit_hm3", ascending=False)
              .head(12)[["clv", "nombre", "estado", "rha_display",
                         "deficit_hm3", "recarga", "extraccion", "pob_total"]])
    top.to_csv(f"{PROC}/top_deficit.csv", index=False, encoding="utf-8")

    # Agregado por RHA
    rha = (ac.groupby("rha_display")
             .agg(n=("clv", "size"),
                  n_sin=("sin_disponibilidad", "sum"),
                  deficit=("deficit_hm3", "sum"),
                  pob=("pob_total", "sum"),
                  pob_sin=("pob_total", lambda s: 0.0))
             .reset_index())
    rha["pob_sin"] = ac[ac.sin_disponibilidad].groupby("rha_display").pob_total.sum().reindex(rha.rha_display).fillna(0).values
    rha.to_csv(f"{PROC}/rha.csv", index=False, encoding="utf-8")

    with open(f"{PROC}/stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # 5. Salidas
    # ------------------------------------------------------------------
    cols = ["clv", "nombre", "estado", "rha", "rha_display", "area_km2",
            "recarga", "descarga_natural", "concesionado", "extraccion",
            "disponibilidad", "deficit_hm3", "ratio_extraccion",
            "sin_disponibilidad", "sobrexplotado", "condicion",
            "pob_total", "pob_urbana", "n_localidades", "geometry"]
    ac[cols].to_file(f"{PROC}/acuiferos.gpkg", driver="GPKG")
    ac[cols[:-1]].to_csv(f"{PROC}/acuiferos_atributos.csv", index=False,
                         encoding="utf-8")

    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("\nTop 12 déficit:")
    print(top.to_string(index=False))
    print("\nRHA:")
    print(rha.sort_values("deficit", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
