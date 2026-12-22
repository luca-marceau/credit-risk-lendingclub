"""Smoke tests on the Parquet files built by `make data`."""
import pytest

from credit_risk.db import connect
from credit_risk.ingest import ACCEPTED_PQ, REJECTED_PQ

pytestmark = pytest.mark.skipif(not ACCEPTED_PQ.exists(), reason="run `make data` first")


def test_accepted_has_over_a_million_rows():
    n = connect().execute(f"SELECT count(*) FROM '{ACCEPTED_PQ}'").fetchone()[0]
    assert n > 1_000_000


def test_accepted_ids_are_numeric_and_unique():
    n, n_unique, n_bad = connect().execute(f"""
        SELECT count(*), count(DISTINCT id), count(*) FILTER (WHERE NOT regexp_matches(id, '^[0-9]+$'))
        FROM '{ACCEPTED_PQ}'""").fetchone()
    assert n_bad == 0
    assert n == n_unique


def test_dates_and_term_are_typed():
    rows = connect().execute(f"DESCRIBE SELECT issue_d, earliest_cr_line, term FROM '{ACCEPTED_PQ}'").fetchall()
    types = {r[0]: r[1] for r in rows}
    assert types["issue_d"] == "DATE"
    assert types["earliest_cr_line"] == "DATE"
    assert types["term"] == "INTEGER"


def test_rejected_exists_and_is_large():
    if not REJECTED_PQ.exists():
        pytest.skip("rejected file not ingested")
    n = connect().execute(f"SELECT count(*) FROM '{REJECTED_PQ}'").fetchone()[0]
    assert n > 1_000_000
