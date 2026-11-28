# -*- coding: utf-8 -*-
"""
#30DayMapChallenge 2026 — Día 27: New tool
Paso 2: Consolidación en DuckDB + Joins espaciales con DuckDB Spatial (ST_Intersects)
contra países (Natural Earth) y biomas/ecorregiones (WWF Ecoregions 2017).

Entradas:
  - data/processed/day27/parts/h0=*.parquet
  - data/processed/day27/benchmark.json
  - data/raw/day04/ne_50m_admin_0_countries.geojson
  - data/raw/day08/Ecoregions2017.shp

Salidas:
  - data/processed/day27/gbif_h4_global.parquet
  - data/processed/day27/summary_stats.json
  - data/processed/day27/continent_summary.csv
  - data/processed/day27/biome_summary.csv

Autor: Fernando Dorantes Nieto (@FerDoranNie)
Entorno: Anaconda (data_engineering)
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import duckdb
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import pyarrow as pa
import shapely

ROOT = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT / "data" / "processed" / "day27"
PARTS_GLOB = (PROC_DIR / "parts" / "h0=*.parquet").as_posix()
BENCHMARK_PATH = PROC_DIR / "benchmark.json"

COUNTRIES_PATH = ROOT / "data" / "raw" / "day04" / "ne_50m_admin_0_countries.geojson"
ECOREGIONS_PATH = ROOT / "data" / "raw" / "day08" / "Ecoregions2017.shp"

OUT_PARQUET = PROC_DIR / "gbif_h4_global.parquet"
OUT_STATS = PROC_DIR / "summary_stats.json"
OUT_CONT_CSV = PROC_DIR / "continent_summary.csv"
OUT_BIOME_CSV = PROC_DIR / "biome_summary.csv"


def main() -> None:
    t0 = time.time()
    con = duckdb.connect()
    con.execute("PRAGMA threads=8;")
    con.execute("INSTALL spatial; LOAD spatial;")

    # 1. Auditoría global antes de filtrar h4=0
    audit = con.execute(f"""
        SELECT
            COUNT(*) AS raw_part_rows,
            SUM(total_n)::BIGINT AS total_occurrences_all,
            SUM(total_n) FILTER (WHERE h4 IS NULL OR h4 = 0)::BIGINT AS excluded_zero_h4,
            SUM(n_aves + n_insecta + n_plantae + n_fungi + n_other_animalia + n_other_life)::BIGINT AS tax_sum,
            SUM(n_human + n_specimen + n_machine + n_other_bor)::BIGINT AS bor_sum
        FROM read_parquet('{PARTS_GLOB}')
    """).fetchone()

    total_all = int(audit[1])
    excluded_h4 = int(audit[2] or 0)
    tax_sum = int(audit[3])
    bor_sum = int(audit[4])
    assert tax_sum == total_all, f"Descuadre taxonómico: {tax_sum} != {total_all}"
    assert bor_sum == total_all, f"Descuadre basisOfRecord: {bor_sum} != {total_all}"
    print(
        f"Auditoría exacta: {total_all:,} registros totales | "
        f"excluidos sin H4 válido: {excluded_h4:,}",
        flush=True,
    )

    # 2. Consolidar por h4 y convertir a h4_hex
    df = con.execute(f"""
        SELECT
            h4,
            lower(printf('%x', h4)) AS h4_hex,
            SUM(total_n)::BIGINT AS total_n,
            SUM(n_human)::BIGINT AS n_human,
            SUM(n_preserved)::BIGINT AS n_preserved,
            SUM(n_specimen)::BIGINT AS n_specimen,
            SUM(n_machine)::BIGINT AS n_machine,
            SUM(n_other_bor)::BIGINT AS n_other_bor,
            SUM(n_aves)::BIGINT AS n_aves,
            SUM(n_insecta)::BIGINT AS n_insecta,
            SUM(n_plantae)::BIGINT AS n_plantae,
            SUM(n_fungi)::BIGINT AS n_fungi,
            SUM(n_other_animalia)::BIGINT AS n_other_animalia,
            SUM(n_other_life)::BIGINT AS n_other_life,
            SUM(n_aves_human)::BIGINT AS n_aves_human,
            SUM(n_nonaves_specimen)::BIGINT AS n_nonaves_specimen
        FROM read_parquet('{PARTS_GLOB}')
        WHERE h4 IS NOT NULL AND h4 > 0
        GROUP BY h4
    """).df()

    # Validar celdas H3 y obtener centroide (lat, lon) y polígono WKB
    valid_mask = df["h4_hex"].map(h3.is_valid_cell)
    n_invalid = int((~valid_mask).sum())
    if n_invalid > 0:
        print(f"Advertencia: {n_invalid} celdas H3 inválidas excluidas.", flush=True)
        df = df[valid_mask].copy()

    lat_lons = [h3.cell_to_latlng(c) for c in df["h4_hex"]]
    df["lat"] = [ll[0] for ll in lat_lons]
    df["lon"] = [ll[1] for ll in lat_lons]

    # Polígono de cada hexágono H3 como WKB (para GeoParquet)
    rings = []
    for c in df["h4_hex"]:
        b = h3.cell_to_boundary(c)  # lista de (lat, lon)
        coords = [(lon, lat) for lat, lon in b]
        coords.append(coords[0])
        rings.append(shapely.Polygon(coords))
    df["geom_wkb"] = shapely.to_wkb(rings)

    print(
        f"Hexágonos H3 res-4 válidos: {len(df):,} | "
        f"Ejecutando joins espaciales en DuckDB Spatial...",
        flush=True,
    )

    # 3. Registrar tabla en DuckDB y hacer joins espaciales reales con ST_Intersects
    arrow_in = pa.Table.from_pandas(df, preserve_index=False)
    con.register("h3_agg", arrow_in)

    t_join = time.time()
    con.execute(f"""
        CREATE TEMP TABLE countries AS
        SELECT
            CASE CONTINENT
                WHEN 'North America' THEN 'Norteamérica'
                WHEN 'South America' THEN 'Sudamérica'
                WHEN 'Europe' THEN 'Europa'
                WHEN 'Africa' THEN 'África'
                WHEN 'Asia' THEN 'Asia'
                WHEN 'Oceania' THEN 'Oceanía'
                WHEN 'Antarctica' THEN 'Antártida'
                WHEN 'Seven seas (open ocean)' THEN 'Océanos y mares'
                ELSE COALESCE(NULLIF(CONTINENT, ''), 'Desconocido')
            END AS continent,
            COALESCE(NULLIF(REGION_UN, ''), 'Desconocido') AS region_un,
            COALESCE(NULLIF(NAME_ES, ''), ADMIN) AS country_name,
            COALESCE(NULLIF(ISO_A2_EH, '-99'), ISO_A2) AS iso_a2,
            UNNEST(ST_Dump(ST_MakeValid(geom))).geom AS geom
        FROM ST_Read('{COUNTRIES_PATH.as_posix()}')
        WHERE ADMIN != 'Antarctica' OR CONTINENT = 'Antarctica';
    """)
    print(f"  countries cargado y explotado en {time.time() - t_join:.2f}s", flush=True)

    # Paso intermedio en DuckDB Spatial: INNER JOIN puro para activar SPATIAL_JOIN R-Tree
    con.execute("""
        CREATE TEMP TABLE matched_country AS
        WITH pts AS (
            SELECT h4_hex, ST_Point(lon, lat) AS pt_geom
            FROM h3_agg
        )
        SELECT
            p.h4_hex,
            c.continent,
            c.region_un,
            c.country_name,
            c.iso_a2
        FROM pts p
        INNER JOIN countries c
          ON ST_Intersects(p.pt_geom, c.geom)
        QUALIFY ROW_NUMBER() OVER (
            PARTITION BY p.h4_hex
            ORDER BY (c.continent = 'Océanos y mares') ASC, c.country_name NULLS LAST
        ) = 1;
    """)

    con.execute("""
        CREATE TEMP TABLE with_country AS
        SELECT
            h.*,
            mc.continent,
            mc.region_un,
            mc.country_name,
            mc.iso_a2,
            (mc.country_name IS NOT NULL AND mc.continent != 'Océanos y mares') AS is_land
        FROM h3_agg h
        LEFT JOIN matched_country mc
          ON h.h4_hex = mc.h4_hex;
    """)
    print(f"  join DuckDB Spatial (countries) completado en {time.time() - t_join:.2f}s", flush=True)

    # Ecoregiones WWF (243 MB): lectura rápida con geopandas + explode + STRtree sobre centroides terrestres
    t_eco = time.time()
    land_df = con.execute(
        "SELECT h4_hex, lon, lat FROM with_country WHERE is_land"
    ).df()
    eco_gdf = gpd.read_file(
        ECOREGIONS_PATH, columns=["REALM", "BIOME_NAME", "SHAPE_AREA"]
    ).explode(index_parts=False).reset_index(drop=True)
    eco_geoms = eco_gdf.geometry.values
    shapely.prepare(eco_geoms)
    tree = shapely.STRtree(eco_geoms)

    land_pts = shapely.points(land_df["lon"].to_numpy(), land_df["lat"].to_numpy())
    pt_idx, poly_idx = tree.query(land_pts, predicate="intersects")
    if len(pt_idx) > 0:
        matches = pd.DataFrame({
            "h4_hex": land_df["h4_hex"].to_numpy()[pt_idx],
            "realm": eco_gdf["REALM"].to_numpy()[poly_idx],
            "biome_name": eco_gdf["BIOME_NAME"].to_numpy()[poly_idx],
            "eco_area": eco_gdf["SHAPE_AREA"].to_numpy()[poly_idx],
        })
        matches = (
            matches.sort_values("eco_area", ascending=False)
            .drop_duplicates("h4_hex")[["h4_hex", "realm", "biome_name"]]
        )
    else:
        matches = pd.DataFrame(columns=["h4_hex", "realm", "biome_name"])

    con.register("eco_matches", pa.Table.from_pandas(matches, preserve_index=False))
    print(
        f"  ecoregions (STRtree sobre {len(land_df):,} celdas terrestres) en {time.time() - t_eco:.2f}s "
        f"({len(matches):,} asignadas)",
        flush=True,
    )

    enriched_sql = """
        WITH with_eco AS (
            SELECT
                wc.*,
                em.realm,
                em.biome_name
            FROM with_country wc
            LEFT JOIN eco_matches em
              ON wc.h4_hex = em.h4_hex
        ),
        metrics AS (
            SELECT
                h4,
                h4_hex,
                lon,
                lat,
                COALESCE(is_land, FALSE) AS is_land,
                CASE
                    WHEN COALESCE(is_land, FALSE) = FALSE THEN 'Océanos y mares'
                    ELSE COALESCE(continent, 'Tierra (sin asignar)')
                END AS macro_region,
                COALESCE(continent, 'Océanos') AS continent,
                region_un,
                country_name,
                iso_a2,
                realm,
                biome_name,
                total_n,
                n_human,
                n_preserved,
                n_specimen,
                n_machine,
                n_other_bor,
                n_aves,
                n_insecta,
                n_plantae,
                n_fungi,
                n_other_animalia,
                n_other_life,
                n_aves_human,
                n_nonaves_specimen,
                ROUND(100.0 * n_aves / total_n, 2) AS pct_aves,
                ROUND(100.0 * n_plantae / total_n, 2) AS pct_plantae,
                ROUND(100.0 * n_insecta / total_n, 2) AS pct_insecta,
                ROUND(100.0 * n_fungi / total_n, 2) AS pct_fungi,
                ROUND(100.0 * n_other_animalia / total_n, 2) AS pct_other_animalia,
                ROUND(100.0 * n_other_life / total_n, 2) AS pct_other_life,
                ROUND(100.0 * n_human / total_n, 2) AS pct_human,
                ROUND(100.0 * n_specimen / total_n, 2) AS pct_specimen,
                ROUND(100.0 * n_preserved / total_n, 2) AS pct_preserved,
                ROUND(100.0 * n_machine / total_n, 2) AS pct_machine,
                ROUND(100.0 * n_other_bor / total_n, 2) AS pct_other_bor,
                CASE
                    WHEN (n_human + n_specimen) = 0 THEN NULL
                    ELSE ROUND(100.0 * (n_human - n_specimen) / (n_human + n_specimen), 2)
                END AS museum_vs_citizen,
                CASE
                    WHEN n_aves >= GREATEST(n_plantae, n_insecta, n_fungi, n_other_animalia, n_other_life) THEN 'Aves'
                    WHEN n_plantae >= GREATEST(n_aves, n_insecta, n_fungi, n_other_animalia, n_other_life) THEN 'Plantas'
                    WHEN n_insecta >= GREATEST(n_aves, n_plantae, n_fungi, n_other_animalia, n_other_life) THEN 'Insectos'
                    WHEN n_fungi >= GREATEST(n_aves, n_plantae, n_insecta, n_other_animalia, n_other_life) THEN 'Hongos'
                    WHEN n_other_animalia >= GREATEST(n_aves, n_plantae, n_insecta, n_fungi, n_other_life) THEN 'Otros animales'
                    ELSE 'Otros/Microb.'
                END AS dom_group,
                CASE
                    WHEN (100.0 * n_human / total_n) >= 70.0 THEN 'Ciencia ciudadana'
                    WHEN (100.0 * n_specimen / total_n) >= 50.0 THEN 'Museos y herbarios'
                    WHEN (100.0 * n_machine / total_n) >= 50.0 THEN 'Sensores y eDNA'
                    ELSE 'Híbrido'
                END AS epistemic_class,
                geom_wkb AS geometry
            FROM with_eco
        )
        SELECT * FROM metrics
    """

    con.execute(
        f"COPY ({enriched_sql}) TO '{OUT_PARQUET.as_posix()}' "
        "(FORMAT PARQUET, COMPRESSION ZSTD);"
    )
    dt_join = time.time() - t_join
    print(
        f"DuckDB Spatial joins + exportación a {OUT_PARQUET.name} en {dt_join:.2f}s",
        flush=True,
    )

    # 4. Resúmenes estadísticos desde el Parquet final
    pq_p = OUT_PARQUET.as_posix()
    g = con.execute(f"""
        SELECT
            COUNT(*)::BIGINT AS hex_cells,
            COUNT(*) FILTER (WHERE is_land)::BIGINT AS hex_land,
            COUNT(*) FILTER (WHERE NOT is_land)::BIGINT AS hex_ocean,
            SUM(total_n)::BIGINT AS total_n,
            SUM(total_n) FILTER (WHERE is_land)::BIGINT AS total_land,
            SUM(total_n) FILTER (WHERE NOT is_land)::BIGINT AS total_ocean,
            SUM(n_human)::BIGINT AS n_human,
            SUM(n_preserved)::BIGINT AS n_preserved,
            SUM(n_specimen)::BIGINT AS n_specimen,
            SUM(n_machine)::BIGINT AS n_machine,
            SUM(n_other_bor)::BIGINT AS n_other_bor,
            SUM(n_aves)::BIGINT AS n_aves,
            SUM(n_plantae)::BIGINT AS n_plantae,
            SUM(n_insecta)::BIGINT AS n_insecta,
            SUM(n_fungi)::BIGINT AS n_fungi,
            SUM(n_other_animalia)::BIGINT AS n_other_animalia,
            SUM(n_other_life)::BIGINT AS n_other_life,
            SUM(n_aves_human)::BIGINT AS n_aves_human,
            SUM(n_nonaves_specimen)::BIGINT AS n_nonaves_specimen,
            COUNT(*) FILTER (WHERE epistemic_class = 'Ciencia ciudadana')::BIGINT AS hex_citizen,
            COUNT(*) FILTER (WHERE epistemic_class = 'Museos y herbarios')::BIGINT AS hex_museum,
            COUNT(*) FILTER (WHERE epistemic_class = 'Sensores y eDNA')::BIGINT AS hex_machine,
            COUNT(*) FILTER (WHERE epistemic_class = 'Híbrido')::BIGINT AS hex_hybrid,
            COUNT(*) FILTER (WHERE dom_group = 'Aves')::BIGINT AS hex_dom_aves,
            COUNT(*) FILTER (WHERE dom_group = 'Plantas')::BIGINT AS hex_dom_plantas,
            COUNT(*) FILTER (WHERE dom_group = 'Insectos')::BIGINT AS hex_dom_insectos,
            COUNT(*) FILTER (WHERE dom_group = 'Hongos')::BIGINT AS hex_dom_hongos,
            COUNT(*) FILTER (WHERE dom_group = 'Otros animales')::BIGINT AS hex_dom_otros_anim,
            COUNT(*) FILTER (WHERE dom_group = 'Otros/Microb.')::BIGINT AS hex_dom_otros_life,
            MAX(total_n)::BIGINT AS max_hex_n,
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_n) AS median_hex_n
        FROM read_parquet('{pq_p}')
    """).df().iloc[0].to_dict()

    cont_df = con.execute(f"""
        SELECT
            macro_region,
            COUNT(*)::BIGINT AS hex_cells,
            SUM(total_n)::BIGINT AS total_n,
            ROUND(100.0 * SUM(total_n) / (SELECT SUM(total_n) FROM read_parquet('{pq_p}')), 2) AS share_global_pct,
            ROUND(100.0 * SUM(n_human) / SUM(total_n), 2) AS pct_human,
            ROUND(100.0 * SUM(n_specimen) / SUM(total_n), 2) AS pct_specimen,
            ROUND(100.0 * SUM(n_machine) / SUM(total_n), 2) AS pct_machine,
            ROUND(100.0 * SUM(n_other_bor) / SUM(total_n), 2) AS pct_other_bor,
            ROUND(100.0 * SUM(n_aves) / SUM(total_n), 2) AS pct_aves,
            ROUND(100.0 * SUM(n_plantae) / SUM(total_n), 2) AS pct_plantae,
            ROUND(100.0 * SUM(n_insecta) / SUM(total_n), 2) AS pct_insecta,
            ROUND(100.0 * SUM(n_fungi) / SUM(total_n), 2) AS pct_fungi,
            ROUND(100.0 * SUM(n_other_animalia) / SUM(total_n), 2) AS pct_other_animalia,
            ROUND(100.0 * SUM(n_other_life) / SUM(total_n), 2) AS pct_other_life
        FROM read_parquet('{pq_p}')
        GROUP BY 1
        ORDER BY total_n DESC
    """).df()
    cont_df.to_csv(OUT_CONT_CSV, index=False, encoding="utf-8")

    biome_df = con.execute(f"""
        SELECT
            COALESCE(biome_name, 'Sin bioma terrestre / Océanos') AS biome_name,
            COUNT(*)::BIGINT AS hex_cells,
            SUM(total_n)::BIGINT AS total_n,
            ROUND(100.0 * SUM(n_human) / SUM(total_n), 2) AS pct_human,
            ROUND(100.0 * SUM(n_specimen) / SUM(total_n), 2) AS pct_specimen,
            ROUND(100.0 * SUM(n_machine) / SUM(total_n), 2) AS pct_machine,
            ROUND(100.0 * SUM(n_aves) / SUM(total_n), 2) AS pct_aves,
            ROUND(100.0 * SUM(n_plantae) / SUM(total_n), 2) AS pct_plantae,
            ROUND(100.0 * SUM(n_insecta) / SUM(total_n), 2) AS pct_insecta
        FROM read_parquet('{pq_p}')
        GROUP BY 1
        ORDER BY total_n DESC
    """).df()
    biome_df.to_csv(OUT_BIOME_CSV, index=False, encoding="utf-8")

    top_countries = con.execute(f"""
        SELECT
            country_name,
            iso_a2,
            COUNT(*)::BIGINT AS hex_cells,
            SUM(total_n)::BIGINT AS total_n,
            ROUND(100.0 * SUM(n_human) / SUM(total_n), 2) AS pct_human,
            ROUND(100.0 * SUM(n_specimen) / SUM(total_n), 2) AS pct_specimen,
            ROUND(100.0 * SUM(n_aves) / SUM(total_n), 2) AS pct_aves
        FROM read_parquet('{pq_p}')
        WHERE is_land AND country_name IS NOT NULL
        GROUP BY 1, 2
        ORDER BY total_n DESC
        LIMIT 20
    """).df()

    top_hexes = con.execute(f"""
        SELECT
            h4_hex, country_name, macro_region, total_n,
            pct_human, pct_specimen, pct_machine, pct_aves, dom_group, lon, lat
        FROM read_parquet('{pq_p}')
        ORDER BY total_n DESC
        LIMIT 10
    """).df()

    bench = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8")) if BENCHMARK_PATH.exists() else {}

    g_clean = {k: (int(v) if isinstance(v, (int,)) or str(type(v)).endswith("int64'>") else float(v)) for k, v in g.items()}
    tn = g_clean["total_n"]
    g_clean["pct_human"] = round(100.0 * g_clean["n_human"] / tn, 2)
    g_clean["pct_specimen"] = round(100.0 * g_clean["n_specimen"] / tn, 2)
    g_clean["pct_preserved"] = round(100.0 * g_clean["n_preserved"] / tn, 2)
    g_clean["pct_machine"] = round(100.0 * g_clean["n_machine"] / tn, 2)
    g_clean["pct_other_bor"] = round(100.0 * g_clean["n_other_bor"] / tn, 2)
    g_clean["pct_aves"] = round(100.0 * g_clean["n_aves"] / tn, 2)
    g_clean["pct_plantae"] = round(100.0 * g_clean["n_plantae"] / tn, 2)
    g_clean["pct_insecta"] = round(100.0 * g_clean["n_insecta"] / tn, 2)
    g_clean["pct_fungi"] = round(100.0 * g_clean["n_fungi"] / tn, 2)
    g_clean["pct_other_animalia"] = round(100.0 * g_clean["n_other_animalia"] / tn, 2)
    g_clean["pct_other_life"] = round(100.0 * g_clean["n_other_life"] / tn, 2)
    g_clean["pct_aves_of_human"] = round(100.0 * g_clean["n_aves_human"] / max(1, g_clean["n_human"]), 2)
    g_clean["pct_nonaves_of_preserved"] = round(100.0 * g_clean["n_nonaves_specimen"] / max(1, g_clean["n_preserved"]), 2)
    g_clean["excluded_zero_h4"] = excluded_h4
    g_clean["total_occurrences_all"] = total_all

    summary = {
        "global": g_clean,
        "continents": cont_df.to_dict(orient="records"),
        "biomes": biome_df.to_dict(orient="records"),
        "top_countries": top_countries.to_dict(orient="records"),
        "top_hexes": top_hexes.to_dict(orient="records"),
        "benchmark": {
            "duckdb_version": bench.get("duckdb_version", duckdb.__version__),
            "remote_dataset_gb": bench.get("remote_dataset_gb"),
            "local_parts_mb": bench.get("local_parts_mb"),
            "parquet_output_mb": round(OUT_PARQUET.stat().st_size / 1e6, 2),
            "cumulative_query_time_s": bench.get("cumulative_query_time_s"),
            "spatial_join_time_s": round(dt_join, 2),
            "total_enrich_time_s": round(time.time() - t0, 2),
        },
    }
    OUT_STATS.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== RESUMEN GLOBAL VERIFICADO ===", flush=True)
    print(f"Total registros en hex H4: {tn:,} en {g_clean['hex_cells']:,} hexágonos ({g_clean['hex_land']:,} tierra, {g_clean['hex_ocean']:,} océano)", flush=True)
    print(f"Evidencia: Human={g_clean['pct_human']}% | Specimen={g_clean['pct_specimen']}% | Machine={g_clean['pct_machine']}% | Otros={g_clean['pct_other_bor']}%", flush=True)
    print(f"Taxonomía: Aves={g_clean['pct_aves']}% | Plantae={g_clean['pct_plantae']}% | Insecta={g_clean['pct_insecta']}% | Fungi={g_clean['pct_fungi']}% | OtrosAnim={g_clean['pct_other_animalia']}% | Otros={g_clean['pct_other_life']}%", flush=True)
    print(f"Cruce clave: {g_clean['pct_aves_of_human']}% de observaciones humanas son Aves; {g_clean['pct_nonaves_of_preserved']}% de especímenes preservados NO son Aves.", flush=True)
    print("\n--- Por macro-región ---", flush=True)
    print(cont_df.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
