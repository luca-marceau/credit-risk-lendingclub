"""The feature table: unique keys, plausible values, no post-origination information."""
import pytest

from credit_risk import leakage
from credit_risk.db import connect
from credit_risk.features import (CATEGORICAL, FEATURES, FEATURES_PQ, NUMERIC, REFERENCE_PQ,
                                  source_columns)

pytestmark = pytest.mark.skipif(not FEATURES_PQ.exists(), reason="run `make features` first")


def test_source_columns_are_application_time():
    assert source_columns() <= set(leakage.APPLICATION)


def test_no_post_origination_or_benchmark_in_features():
    names = set(FEATURES)
    assert names.isdisjoint(leakage.POST_ORIGINATION)
    assert names.isdisjoint(leakage.BENCHMARK)
    assert leakage.TARGET_SOURCE not in names


def test_features_table_columns_are_declared():
    cols = [r[0] for r in connect().execute(f"DESCRIBE SELECT * FROM '{FEATURES_PQ}'").fetchall()]
    allowed = {"id", "issue_d", "term", "is_mature", "target"} | set(FEATURES)
    assert set(cols) == allowed
    assert set(cols).isdisjoint(leakage.POST_ORIGINATION)


def test_ids_unique_in_both_tables():
    con = connect()
    for pq in (FEATURES_PQ, REFERENCE_PQ):
        n, n_distinct = con.execute(f"SELECT count(*), count(DISTINCT id) FROM '{pq}'").fetchone()
        assert n == n_distinct


def test_target_is_binary_or_null():
    values = {r[0] for r in connect().execute(f"SELECT DISTINCT target FROM '{FEATURES_PQ}'").fetchall()}
    assert values <= {0, 1, None}


def test_derived_values_are_possible():
    bad = connect().execute(f"""
        SELECT
            count(*) FILTER (WHERE fico_mean < 300 OR fico_mean > 850),
            count(*) FILTER (WHERE credit_history_years < 0),
            count(*) FILTER (WHERE emp_length_years < 0 OR emp_length_years > 10),
            count(*) FILTER (WHERE loan_amnt <= 0 OR installment <= 0)
        FROM '{FEATURES_PQ}'""").fetchone()
    assert bad == (0, 0, 0, 0)


def test_feature_lists_have_no_duplicates():
    assert len(FEATURES) == len(set(FEATURES))
    assert set(NUMERIC).isdisjoint(CATEGORICAL)


def test_modeling_sample_has_no_negative_dti():
    from credit_risk.splits import load_modeling_data
    assert (load_modeling_data()["dti"].dropna() >= 0).all()
