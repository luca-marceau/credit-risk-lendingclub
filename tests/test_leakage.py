"""No post-origination information may reach the features."""
import pytest

from credit_risk import leakage
from credit_risk.db import connect
from credit_risk.ingest import ACCEPTED_PQ

pytestmark = pytest.mark.skipif(not ACCEPTED_PQ.exists(), reason="run `make data` first")


@pytest.fixture(scope="module")
def table_columns():
    rows = connect().execute(f"DESCRIBE SELECT * FROM '{ACCEPTED_PQ}'").fetchall()
    return [r[0] for r in rows]


def test_every_column_is_classified_once():
    groups = [
        leakage.IDENTIFIERS,
        [leakage.TIME_COLUMN],
        [leakage.TARGET_SOURCE],
        leakage.BENCHMARK,
        list(leakage.POST_ORIGINATION),
        list(leakage.NOT_USED),
        leakage.APPLICATION,
    ]
    flat = [c for g in groups for c in g]
    assert len(flat) == len(set(flat)), "a column appears in more than one group"


def test_table_and_classification_match(table_columns):
    """A new column in the data must be classified explicitly before it can be used."""
    assert set(table_columns) - set(leakage.all_classified()) == set(), "unclassified column"
    assert set(leakage.all_classified()) - set(table_columns) == set(), "classified column not in table"


def test_post_origination_never_in_features():
    assert set(leakage.application_columns()).isdisjoint(leakage.POST_ORIGINATION)


def test_benchmark_target_and_time_not_in_features():
    features = set(leakage.application_columns())
    assert features.isdisjoint(leakage.BENCHMARK)
    assert leakage.TARGET_SOURCE not in features
    assert leakage.TIME_COLUMN not in features


@pytest.mark.parametrize("col", [
    "total_pymnt", "total_rec_prncp", "recoveries", "collection_recovery_fee", "out_prncp",
    "last_pymnt_d", "last_fico_range_high", "last_fico_range_low", "debt_settlement_flag",
    "hardship_flag", "settlement_amount",
])
def test_known_leaky_columns_are_flagged(col):
    assert col in leakage.POST_ORIGINATION
