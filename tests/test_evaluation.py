"""Sanity checks of the metrics against known answers."""
import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from credit_risk import evaluation as ev


@pytest.fixture
def toy():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 4000)
    a = y * 0.8 + rng.normal(size=4000)
    b = y * 0.3 + rng.normal(size=4000)
    return y, a, b


def test_perfect_and_random_scores():
    y = np.array([0, 0, 1, 1])
    assert ev.auc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert ev.gini(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert ev.ks(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0


def test_gini_is_two_auc_minus_one(toy):
    y, a, _ = toy
    assert ev.gini(y, a) == pytest.approx(2 * roc_auc_score(y, a) - 1)


def test_delong_matches_sklearn_auc(toy):
    y, a, b = toy
    auc_a, auc_b, z, p = ev.delong_test(y, a, b)
    assert auc_a == pytest.approx(roc_auc_score(y, a))
    assert auc_b == pytest.approx(roc_auc_score(y, b))
    assert auc_a > auc_b and p < 0.001


def test_delong_same_score_gives_no_difference(toy):
    y, a, _ = toy
    _, _, z, p = ev.delong_test(y, a, a + 0.0)
    assert abs(z) < 1e-6 or np.isnan(z)


def test_bootstrap_interval_contains_estimate(toy):
    y, a, _ = toy
    lo, hi = ev.bootstrap_ci(y, a, n_boot=100)
    assert lo < ev.auc(y, a) < hi


def test_psi_zero_for_identical_and_large_for_shifted():
    rng = np.random.default_rng(1)
    x = rng.normal(size=20000)
    assert ev.psi(x, x) == pytest.approx(0, abs=1e-9)
    assert ev.psi(x, x + 2) > 0.25


def test_decile_table_sorted_by_risk(toy):
    y, a, _ = toy
    t = ev.decile_table(y, a)
    assert t["default_rate"].iloc[0] > t["default_rate"].iloc[-1]
    assert t["n_loans"].sum() == len(y)
