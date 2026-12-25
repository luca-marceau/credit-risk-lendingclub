"""Temporal split: no overlap, only mature labeled 36-month loans."""
import pytest

from credit_risk.features import FEATURES_PQ
from credit_risk.splits import MODEL_TERM, PERIODS, TEST, TRAIN, VALID, get_splits, load_modeling_data

pytestmark = pytest.mark.skipif(not FEATURES_PQ.exists(), reason="run `make features` first")


@pytest.fixture(scope="module")
def data():
    return load_modeling_data()


def test_periods_are_ordered_and_disjoint():
    assert TRAIN[1] < VALID[0] <= VALID[1] < TEST[0]


def test_no_temporal_overlap_between_sets(data):
    train, valid, test = get_splits(data)
    assert train["issue_d"].max() < valid["issue_d"].min()
    assert valid["issue_d"].max() < test["issue_d"].min()


def test_no_loan_in_two_sets(data):
    train, valid, test = get_splits(data)
    ids = [set(x["id"]) for x in (train, valid, test)]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    assert len(data) == sum(len(x) for x in (train, valid, test))


def test_only_labeled_mature_36_month_loans(data):
    assert data["target"].isin([0, 1]).all()
    assert data["split"].isin(list(PERIODS)).all()
    ref_end = data["issue_d"].max()
    assert ref_end <= __import__("pandas").Timestamp("2015-12-31")  # 36 months before 2018-12-31
    assert MODEL_TERM == 36


def test_winsorizing_uses_train_bounds_only(data):
    train, valid, test = get_splits(data)
    raw_max = data.loc[data["split"] == "valid", "annual_inc"].max()
    assert valid["annual_inc"].max() <= raw_max
    assert valid["annual_inc"].max() <= train["annual_inc"].quantile(0.995) + 1e-6
