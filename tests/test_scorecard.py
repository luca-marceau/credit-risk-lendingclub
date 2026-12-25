"""Scorecard: points reproduce the model, signs make sense, preprocessing is fitted on train only."""
import numpy as np
import pandas as pd
import pytest

from credit_risk.features import CATEGORICAL, FEATURES, FEATURES_PQ
from credit_risk.scorecard import WoEScorecard, fit_binning
from credit_risk.splits import RareGrouper, get_splits, load_modeling_data

pytestmark = pytest.mark.skipif(not FEATURES_PQ.exists(), reason="run `make features` first")

VARIABLES = ["fico_mean", "annual_inc", "dti", "payment_to_income", "home_ownership"]


@pytest.fixture(scope="module")
def card_and_data():
    train, valid, _ = get_splits(load_modeling_data())
    train = train.sample(60000, random_state=0)
    binning = fit_binning(train, train["target"], VARIABLES, CATEGORICAL)
    card = WoEScorecard(binning, VARIABLES, CATEGORICAL, pdo=20, base_score=600, base_odds=30).fit(train, train["target"])
    return card, valid.sample(3000, random_state=0)


def test_points_reproduce_the_log_odds(card_and_data):
    card, sample = card_and_data
    p = card.predict_proba(sample)
    expected = card.offset - card.factor * np.log(p / (1 - p))
    assert np.allclose(card.score(sample), expected, atol=1e-6)


def test_pdo_doubles_the_odds(card_and_data):
    card, sample = card_and_data
    p = card.predict_proba(sample)
    score = card.score(sample)
    slope = np.polyfit(-np.log(p / (1 - p)), score, 1)[0]
    assert slope * np.log(2) == pytest.approx(20, abs=1e-6)


def test_coefficients_are_negative(card_and_data):
    # WoE is positive for safe bins, so a safer bin must lower the probability of default
    card, _ = card_and_data
    assert (card.coefficients < 0).all()


def test_higher_fico_gets_more_points(card_and_data):
    card, sample = card_and_data
    low, high = sample.copy(), sample.copy()
    low["fico_mean"], high["fico_mean"] = 640.0, 780.0
    assert (card.points(high)["fico_mean"] > card.points(low)["fico_mean"]).all()


def test_rare_grouper_levels_come_from_train_only():
    train = pd.DataFrame({"purpose": ["a"] * 98 + ["b"] * 2})
    other = pd.DataFrame({"purpose": ["a", "b", "c"]})
    g = RareGrouper(columns=["purpose"], min_share=0.05).fit(train)
    out = g.transform(other)["purpose"].astype(str).tolist()
    assert out == ["a", "rare", "rare"]      # 'b' is rare in train and 'c' was never seen
