"""Out-of-time split of the modeling sample.

The sample is the 36-month loans whose term has fully elapsed before the extraction date
(see notebook 00). Training uses older vintages, validation and test the most recent ones.
"""
import numpy as np
import pandas as pd

from credit_risk.db import connect
from credit_risk.features import CATEGORICAL, FEATURES, FEATURES_PQ, REFERENCE_PQ

SEED = 42
MODEL_TERM = 36
TRAIN = ("2013-01-01", "2014-12-31")
VALID = ("2015-01-01", "2015-06-30")
TEST = ("2015-07-01", "2015-12-31")
PERIODS = {"train": TRAIN, "valid": VALID, "test": TEST}

# winsorized at train percentiles: amounts and ratios with extreme values (notebook 00)
WINSOR_COLS = [
    "annual_inc", "dti", "revol_util", "revol_bal", "payment_to_income", "loan_to_income",
    "revol_bal_to_income", "tot_cur_bal", "total_rev_hi_lim", "avg_cur_bal", "tot_hi_cred_lim",
    "total_bal_ex_mort", "total_bc_limit", "tot_coll_amt",
]


def load_modeling_data(con=None) -> pd.DataFrame:
    """Labeled, mature 36-month loans issued in the train, valid or test period."""
    con = con or connect()
    cols = ", ".join(FEATURES)
    df = con.execute(f"""
        SELECT id, issue_d, target, {cols}
        FROM '{FEATURES_PQ}'
        WHERE term = {MODEL_TERM}
          AND is_mature
          AND target IS NOT NULL
          AND issue_d BETWEEN DATE '{TRAIN[0]}' AND DATE '{TEST[1]}'
          AND annual_inc > 0           -- 2 loans with no income (notebook 00)
          AND open_acc <= total_acc    -- 2 loans with more open than total accounts
          AND COALESCE(dti, 0) >= 0    -- 2 loans issued after 2015 have a DTI of -1
    """).df()
    df["split"] = assign_split(df["issue_d"])
    for c in CATEGORICAL:
        df[c] = df[c].astype("category")
    return df


def assign_split(issue_d: pd.Series) -> pd.Series:
    d = pd.to_datetime(issue_d)
    split = pd.Series(np.nan, index=issue_d.index, dtype="object")
    for name, (start, end) in PERIODS.items():
        split[(d >= start) & (d <= end)] = name
    return split


class Winsorizer:
    """Clip chosen columns at percentiles learned on the training set only."""

    def __init__(self, columns=WINSOR_COLS, lower=0.005, upper=0.995):
        self.columns, self.lower, self.upper = columns, lower, upper

    def fit(self, train: pd.DataFrame):
        self.bounds_ = {c: (train[c].quantile(self.lower), train[c].quantile(self.upper)) for c in self.columns}
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for c, (lo, hi) in self.bounds_.items():
            out[c] = out[c].clip(lo, hi)
        return out


class RareGrouper:
    """Merge categories that are rare in the training set into a single 'rare' level.

    Levels are chosen on the training set only; a level never seen in training also becomes 'rare'.
    """

    def __init__(self, columns=CATEGORICAL, min_share=0.01):
        self.columns, self.min_share = columns, min_share

    def fit(self, train: pd.DataFrame):
        self.keep_ = {}
        for c in self.columns:
            share = train[c].astype(str).value_counts(normalize=True)
            self.keep_[c] = sorted(share[share >= self.min_share].index)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for c, keep in self.keep_.items():
            values = out[c].astype(str).where(out[c].astype(str).isin(keep), "rare")
            out[c] = pd.Categorical(values, categories=sorted(set(keep) | {"rare"}))
        return out


def get_splits(df: pd.DataFrame, winsorize: bool = True, group_rare: bool = True):
    """Return train, valid, test frames; every preprocessing step is fitted on train only."""
    parts = {name: df[df["split"] == name].reset_index(drop=True) for name in PERIODS}
    if winsorize:
        w = Winsorizer().fit(parts["train"])
        parts = {k: w.transform(v) for k, v in parts.items()}
    if group_rare:
        g = RareGrouper().fit(parts["train"])
        parts = {k: g.transform(v) for k, v in parts.items()}
    return parts["train"], parts["valid"], parts["test"]


def load_reference(ids=None, con=None) -> pd.DataFrame:
    """Benchmark and repayment columns, for evaluation only (never features)."""
    con = con or connect()
    ref = con.execute(f"SELECT * FROM '{REFERENCE_PQ}'").df()
    return ref if ids is None else ref[ref["id"].isin(ids)].reset_index(drop=True)
