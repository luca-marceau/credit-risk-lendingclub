"""Scoring metrics, uncertainty and monitoring helpers."""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve


def auc(y, score) -> float:
    return roc_auc_score(y, score)


def gini(y, score) -> float:
    """Gini = 2 * AUC - 1. Rescales AUC so that 0 is random and 1 is perfect."""
    return 2 * roc_auc_score(y, score) - 1


def ks(y, score) -> float:
    """Kolmogorov-Smirnov: largest gap between the cumulative score distributions of defaults and non-defaults."""
    fpr, tpr, _ = roc_curve(y, score)
    return float(np.max(tpr - fpr))


def brier(y, prob) -> float:
    return brier_score_loss(y, prob)


def bootstrap_ci(y, score, metric=auc, n_boot=300, alpha=0.05, seed=42):
    """Percentile bootstrap interval of a metric (resampling loans)."""
    y, score = np.asarray(y), np.asarray(score)
    rng = np.random.default_rng(seed)
    n = len(y)
    values = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if y[idx].min() == y[idx].max():
            continue
        values.append(metric(y[idx], score[idx]))
    lo, hi = np.quantile(values, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def _midrank(x):
    order = np.argsort(x)
    sorted_x = x[order]
    n = len(x)
    ranks = np.zeros(n)
    i = 0
    while i < n:
        j = i
        while j < n and sorted_x[j] == sorted_x[i]:
            j += 1
        ranks[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    out = np.empty(n)
    out[order] = ranks
    return out


def delong_test(y, score_a, score_b):
    """DeLong test for two correlated AUCs on the same loans.

    Returns (auc_a, auc_b, z, p_value). Null hypothesis: the two AUCs are equal.
    """
    y = np.asarray(y)
    pos, neg = y == 1, y == 0
    m, n = pos.sum(), neg.sum()
    aucs, v10, v01 = [], [], []
    for s in (np.asarray(score_a), np.asarray(score_b)):
        tx, ty, tz = _midrank(s[pos]), _midrank(s[neg]), _midrank(s)
        aucs.append((tz[pos].sum() - m * (m + 1) / 2) / (m * n))
        v10.append((tz[pos] - tx) / n)
        v01.append(1 - (tz[neg] - ty) / m)
    s10, s01 = np.cov(np.vstack(v10)), np.cov(np.vstack(v01))
    cov = s10 / m + s01 / n
    diff = aucs[0] - aucs[1]
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    z = diff / np.sqrt(var)
    return float(aucs[0]), float(aucs[1]), float(z), float(2 * stats.norm.sf(abs(z)))


def decile_table(y, score, n_bins=10) -> pd.DataFrame:
    """Gains / lift table. Decile 1 holds the riskiest loans (highest score)."""
    d = pd.DataFrame({"y": np.asarray(y), "score": np.asarray(score)})
    d["decile"] = pd.qcut(d["score"].rank(method="first", ascending=False), n_bins, labels=range(1, n_bins + 1))
    t = d.groupby("decile", observed=True).agg(n_loans=("y", "size"), n_defaults=("y", "sum"),
                                               avg_score=("score", "mean"))
    t["default_rate"] = t["n_defaults"] / t["n_loans"]
    t["lift"] = t["default_rate"] / d["y"].mean()
    t["cum_defaults_captured"] = t["n_defaults"].cumsum() / t["n_defaults"].sum()
    return t.reset_index()


def calibration_table(y, prob, n_bins=10) -> pd.DataFrame:
    """Predicted probability against observed default rate, by quantile bin of the prediction."""
    d = pd.DataFrame({"y": np.asarray(y), "p": np.asarray(prob)})
    d["bin"] = pd.qcut(d["p"].rank(method="first"), n_bins, labels=range(1, n_bins + 1))
    return d.groupby("bin", observed=True).agg(n_loans=("y", "size"), mean_predicted=("p", "mean"),
                                               observed_rate=("y", "mean")).reset_index()


def psi(expected, actual, n_bins=10, eps=1e-4) -> float:
    """Population Stability Index between a reference sample and a new one.

    Bins come from the reference quantiles. Rule of thumb: < 0.10 stable,
    0.10-0.25 moderate shift, > 0.25 large shift.
    """
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    expected, actual = expected[~np.isnan(expected)], actual[~np.isnan(actual)]
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, n_bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, eps, None), np.clip(a, eps, None)
    return float(np.sum((a - e) * np.log(a / e)))
