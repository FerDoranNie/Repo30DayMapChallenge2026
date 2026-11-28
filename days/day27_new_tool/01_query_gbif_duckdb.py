# -*- coding: utf-8 -*-
"""
#30DayMapChallenge 2026 — Día 27: New tool
Paso 1: Consulta streaming sobre los 3,570 millones de registros de GBIF (2026-09)
en Source Cooperative usando DuckDB + httpfs con projection pushdown.

Lee únicamente 4 columnas ligeras (h4, kingdom, class, basisofrecord) de las
122 particiones H3 res-0 (h0), guardando un checkpoint Parquet por partición en
data/processed/day27/parts/ para que el proceso sea 100% reanudable.

Autor: Fernando Dorantes Nieto (@FerDoranNie)
Entorno: Anaconda (data_engineering)
"""

from __future__ import annotations

import argparse
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT / "data" / "processed" / "day27"
PARTS_DIR = PROC_DIR / "parts"
PROC_DIR.mkdir(parents=True, exist_ok=True)
PARTS_DIR.mkdir(parents=True, exist_ok=True)

MANIFEST_PATH = PROC_DIR / "partitions_manifest.json"
INSPECTION_PATH = PROC_DIR / "schema_inspection.json"
BENCHMARK_PATH = PROC_DIR / "benchmark.json"

S3_LIST_URL = (
    "https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/"
    "?list-type=2&prefix=cboettig/gbif/2026-09/hex/"
)
S3_BASE_HTTPS = (
    "https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/"
)
NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}


def fetch_manifest(force: bool = False) -> list[dict]:
    """Lista las 122 particiones h0 del snapshot GBIF 2026-09 en Source Cooperative."""
    if MANIFEST_PATH.exists() and not force:
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    items: list[dict] = []
    token: str | None = None
    while True:
        url = S3_LIST_URL + (
            f"&continuation-token={requests.utils.quote(token)}" if token else ""
        )
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        for obj in root.findall(".//s3:Contents", NS):
            key = obj.find("s3:Key", NS).text
            size = int(obj.find("s3:Size", NS).text)
            if not key.endswith(".parquet"):
                continue
            m = re.search(r"h0=(\d+)/", key)
            h0_id = m.group(1) if m else Path(key).parent.name
            items.append({
                "h0": h0_id,
                "key": key,
                "url": S3_BASE_HTTPS + key,
                "size_bytes": size,
                "size_mb": round(size / 1e6, 3),
            })
        nxt = root.find(".//s3:NextContinuationToken", NS)
        if nxt is None:
            break
        token = nxt.text

    items.sort(key=lambda d: d["size_bytes"])
    MANIFEST_PATH.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return items


def init_duckdb(threads: int = 8) -> duckdb.DuckDBPyConnection:
    """Inicializa DuckDB con httpfs para lectura columnar remota por rangos HTTP."""
    con = duckdb.connect()
    con.execute(f"PRAGMA threads={threads};")
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("SET enable_http_metadata_cache=true;")
    con.execute("SET http_timeout=120000;")
    con.execute("SET http_retries=5;")
    return con


def inspect_smallest_partition(
    con: duckdb.DuckDBPyConnection, part: dict
) -> dict:
    """Inspecciona valores reales de basisofrecord, kingdom y class en la partición más pequeña."""
    url = part["url"]
    bor = con.execute(
        f"SELECT basisofrecord, COUNT(*) AS n FROM read_parquet('{url}') "
        "GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    kng = con.execute(
        f"SELECT kingdom, COUNT(*) AS n FROM read_parquet('{url}') "
        "GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    cls = con.execute(
        f"SELECT kingdom, \"class\", COUNT(*) AS n FROM read_parquet('{url}') "
        "GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 20"
    ).fetchall()
    h4_stats = con.execute(
        f"SELECT typeof(ANY_VALUE(h4)), COUNT(*), COUNT(*) FILTER (WHERE h4 IS NULL OR h4 = 0) "
        f"FROM read_parquet('{url}')"
    ).fetchone()

    info = {
        "partition_h0": part["h0"],
        "size_mb": part["size_mb"],
        "h4_typeof": str(h4_stats[0]),
        "total_rows": int(h4_stats[1]),
        "null_or_zero_h4": int(h4_stats[2]),
        "basisofrecord": [{"value": r[0], "n": int(r[1])} for r in bor],
        "kingdom": [{"value": r[0], "n": int(r[1])} for r in kng],
        "top_classes": [
            {"kingdom": r[0], "class": r[1], "n": int(r[2])} for r in cls
        ],
    }
    INSPECTION_PATH.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def query_partition_sql(url: str, out_path: Path) -> str:
    """Construye la consulta DuckDB de agregación H3 res-4 con projection pushdown."""
    out_posix = out_path.as_posix()
    return f"""
    COPY (
        SELECT
            COALESCE(h4, 0::UBIGINT) AS h4,
            COUNT(*)::BIGINT AS total_n,
            COUNT(*) FILTER (WHERE basisofrecord = 'HUMAN_OBSERVATION')::BIGINT AS n_human,
            COUNT(*) FILTER (WHERE basisofrecord = 'PRESERVED_SPECIMEN')::BIGINT AS n_preserved,
            COUNT(*) FILTER (
                WHERE basisofrecord IN (
                    'PRESERVED_SPECIMEN', 'FOSSIL_SPECIMEN',
                    'LIVING_SPECIMEN', 'MATERIAL_CITATION'
                )
            )::BIGINT AS n_specimen,
            COUNT(*) FILTER (
                WHERE basisofrecord IN ('MACHINE_OBSERVATION', 'MATERIAL_SAMPLE')
            )::BIGINT AS n_machine,
            COUNT(*) FILTER (
                WHERE basisofrecord IS NULL OR basisofrecord NOT IN (
                    'HUMAN_OBSERVATION', 'PRESERVED_SPECIMEN',
                    'FOSSIL_SPECIMEN', 'LIVING_SPECIMEN', 'MATERIAL_CITATION',
                    'MACHINE_OBSERVATION', 'MATERIAL_SAMPLE'
                )
            )::BIGINT AS n_other_bor,
            COUNT(*) FILTER (WHERE "class" = 'Aves')::BIGINT AS n_aves,
            COUNT(*) FILTER (WHERE "class" = 'Insecta')::BIGINT AS n_insecta,
            COUNT(*) FILTER (
                WHERE kingdom = 'Plantae' AND COALESCE("class", '') NOT IN ('Aves', 'Insecta')
            )::BIGINT AS n_plantae,
            COUNT(*) FILTER (
                WHERE kingdom = 'Fungi' AND COALESCE("class", '') NOT IN ('Aves', 'Insecta')
            )::BIGINT AS n_fungi,
            COUNT(*) FILTER (
                WHERE kingdom = 'Animalia' AND COALESCE("class", '') NOT IN ('Aves', 'Insecta')
            )::BIGINT AS n_other_animalia,
            COUNT(*) FILTER (
                WHERE COALESCE("class", '') NOT IN ('Aves', 'Insecta')
                  AND COALESCE(kingdom, '') NOT IN ('Plantae', 'Fungi', 'Animalia')
            )::BIGINT AS n_other_life,
            COUNT(*) FILTER (
                WHERE "class" = 'Aves' AND basisofrecord = 'HUMAN_OBSERVATION'
            )::BIGINT AS n_aves_human,
            COUNT(*) FILTER (
                WHERE COALESCE("class", '') != 'Aves' AND basisofrecord = 'PRESERVED_SPECIMEN'
            )::BIGINT AS n_nonaves_specimen
        FROM read_parquet('{url}')
        GROUP BY 1
    ) TO '{out_posix}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """


def is_valid_checkpoint(path: Path) -> tuple[bool, int]:
    """Verifica si un archivo Parquet de checkpoint existe y tiene filas > 0."""
    if not path.exists() or path.stat().st_size == 0:
        return False, 0
    try:
        meta = pq.read_metadata(path)
        return meta.num_rows > 0, int(meta.num_rows)
    except Exception:
        return False, 0


def run_pipeline(inspect_only: bool = False, threads: int = 8) -> None:
    t_start = time.time()
    manifest = fetch_manifest()
    total_remote_gb = sum(p["size_bytes"] for p in manifest) / 1e9
    print(
        f"Manifiesto GBIF 2026-09: {len(manifest)} particiones h0 "
        f"({total_remote_gb:.2f} GB remotos)",
        flush=True,
    )

    con = init_duckdb(threads=threads)
    insp = inspect_smallest_partition(con, manifest[0])
    print(
        f"Inspección partición {insp['partition_h0']} ({insp['size_mb']} MB): "
        f"h4={insp['h4_typeof']}, filas={insp['total_rows']:,}, "
        f"basisofrecord={[b['value'] for b in insp['basisofrecord']]}",
        flush=True,
    )
    if inspect_only:
        return

    part_logs: list[dict] = []
    if BENCHMARK_PATH.exists():
        try:
            prev = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))
            existing_by_h0 = {p["h0"]: p for p in prev.get("partitions", [])}
        except Exception:
            existing_by_h0 = {}
    else:
        existing_by_h0 = {}

    total_rows_processed = 0
    skipped = 0
    computed = 0

    for idx, part in enumerate(manifest, start=1):
        h0 = part["h0"]
        out_path = PARTS_DIR / f"h0={h0}.parquet"
        ok, n_hex = is_valid_checkpoint(out_path)
        if ok:
            skipped += 1
            rec = existing_by_h0.get(h0, {
                "h0": h0,
                "remote_size_mb": part["size_mb"],
                "hex_rows": n_hex,
                "elapsed_s": 0.0,
                "status": "cached",
            })
            part_logs.append(rec)
            continue

        tmp_path = PARTS_DIR / f"h0={h0}.tmp.parquet"
        sql = query_partition_sql(part["url"], tmp_path)

        last_err = None
        dt = 0.0
        for attempt in range(1, 4):
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
                t0 = time.time()
                con.execute(sql)
                dt = time.time() - t0
                tmp_path.replace(out_path)
                break
            except Exception as exc:
                last_err = exc
                wait = 3 ** attempt
                print(
                    f"  [Reintento {attempt}/3] h0={h0} falló ({exc}); "
                    f"esperando {wait}s...",
                    flush=True,
                )
                time.sleep(wait)
                con = init_duckdb(threads=threads)
        else:
            raise RuntimeError(f"Falló partición h0={h0} tras 3 intentos: {last_err}")

        stats = con.execute(
            f"SELECT COUNT(*), SUM(total_n) FROM read_parquet('{out_path.as_posix()}')"
        ).fetchone()
        n_hex = int(stats[0])
        n_occ = int(stats[1] or 0)
        total_rows_processed += n_occ
        computed += 1

        rec = {
            "h0": h0,
            "remote_size_mb": part["size_mb"],
            "hex_rows": n_hex,
            "occurrences": n_occ,
            "elapsed_s": round(dt, 2),
            "status": "queried",
        }
        part_logs.append(rec)
        print(
            f"[{idx:03d}/{len(manifest)}] h0={h0} ({part['size_mb']:8.2f} MB) -> "
            f"{n_occ:12,d} reg. en {n_hex:5,d} hex H4 ({dt:6.2f}s)",
            flush=True,
        )

    # Sumar totales finales sobre las 122 particiones locales
    agg_totals = con.execute(
        f"SELECT COUNT(*), COUNT(DISTINCT h4), SUM(total_n), "
        f"SUM(n_aves + n_insecta + n_plantae + n_fungi + n_other_animalia + n_other_life), "
        f"SUM(n_human + n_specimen + n_machine + n_other_bor) "
        f"FROM read_parquet('{(PARTS_DIR / '*.parquet').as_posix()}')"
    ).fetchone()

    total_elapsed = time.time() - t_start
    total_query_s = sum(p.get("elapsed_s", 0.0) for p in part_logs)
    local_bytes = sum(p.stat().st_size for p in PARTS_DIR.glob("h0=*.parquet"))

    benchmark = {
        "snapshot": "2026-09-01 (cboettig/gbif/2026-09/hex)",
        "duckdb_version": duckdb.__version__,
        "threads": threads,
        "partitions_total": len(manifest),
        "partitions_computed_this_run": computed,
        "partitions_cached": skipped,
        "remote_dataset_gb": round(total_remote_gb, 2),
        "local_parts_mb": round(local_bytes / 1e6, 2),
        "raw_part_rows": int(agg_totals[0]),
        "distinct_h4_cells": int(agg_totals[1]),
        "total_occurrences": int(agg_totals[2]),
        "taxonomic_sum_check": int(agg_totals[3]),
        "bor_sum_check": int(agg_totals[4]),
        "wall_time_this_run_s": round(total_elapsed, 2),
        "cumulative_query_time_s": round(total_query_s, 2),
        "partitions": part_logs,
    }
    BENCHMARK_PATH.write_text(json.dumps(benchmark, indent=2), encoding="utf-8")
    print(
        f"\nCOMPLETADO: {benchmark['total_occurrences']:,} registros en "
        f"{benchmark['distinct_h4_cells']:,} hexágonos H4 | "
        f"Disco local: {benchmark['local_parts_mb']} MB | "
        f"Tiempo corrida: {benchmark['wall_time_this_run_s']}s",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspect-only", action="store_true")
    parser.add_argument("--threads", type=int, default=8)
    args = parser.parse_args()
    run_pipeline(inspect_only=args.inspect_only, threads=args.threads)
