"""DuckDB connection helper shared by notebooks and scripts."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
TMP = ROOT / "data" / "processed" / "duckdb_tmp"


def connect(memory_limit: str = "6GB") -> duckdb.DuckDBPyConnection:
    """In-memory DuckDB with a RAM cap; larger queries spill to TMP on disk."""
    TMP.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{memory_limit}'")
    con.execute(f"SET temp_directory='{TMP}'")
    return con
