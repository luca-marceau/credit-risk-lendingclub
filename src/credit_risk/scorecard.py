"""Credit scorecard: weight of evidence, logistic regression, conversion to points.

Steps, in order:
1. each variable is cut into bins (optbinning, monotone where the data allow it);
2. each bin gets a weight of evidence, WoE = ln(share of repaid loans / share of defaulted loans);
3. a logistic regression predicts default from the WoE values;
4. the log-odds are converted to points: `pdo` points double the odds of being a good loan,
   and `base_score` points correspond to good:bad odds of `base_odds`.

Higher score means lower risk.
"""
import numpy as np
import pandas as pd
from optbinning import BinningProcess
from sklearn.linear_model import LogisticRegression


def fit_binning(train: pd.DataFrame, y, variables, categorical, max_n_bins=8, min_bin_size=0.05,
                monotonic="auto_asc_desc") -> BinningProcess:
    """Optimal binning of every variable on the training set.

    `monotonic` asks each numeric variable for a monotone relation with default, ascending
    or descending, whichever fits better. Missing values get their own bin.
    """
    categorical = [c for c in variables if c in categorical]
    fit_params = {c: {"monotonic_trend": monotonic} for c in variables if c not in categorical}
    bp = BinningProcess(variable_names=list(variables), categorical_variables=categorical,
                        max_n_bins=max_n_bins, min_bin_size=min_bin_size, binning_fit_params=fit_params)
    X = train[list(variables)].copy()
    for c in categorical:
        X[c] = X[c].astype(str)
    return bp.fit(X, np.asarray(y))


class WoEScorecard:
    def __init__(self, binning: BinningProcess, variables, categorical, pdo=20, base_score=600,
                 base_odds=30, C=1.0):
        self.binning, self.variables, self.categorical = binning, list(variables), list(categorical)
        self.pdo, self.base_score, self.base_odds, self.C = pdo, base_score, base_odds, C
        self.factor = pdo / np.log(2)
        self.offset = base_score - self.factor * np.log(base_odds)

    # 1-2. weight of evidence
    def woe(self, df: pd.DataFrame) -> pd.DataFrame:
        out = {}
        for v in self.variables:
            x = df[v].astype(str).to_numpy() if v in self.categorical else df[v].to_numpy(dtype=float)
            ob = self.binning.get_binned_variable(v)
            out[v] = ob.transform(x, metric="woe", metric_missing="empirical", metric_special="empirical")
        return pd.DataFrame(out, index=df.index)

    # 3. logistic regression on the WoE values
    def fit(self, train: pd.DataFrame, y):
        # C is only passed when it differs from sklearn's default (the argument is being renamed in newer versions)
        extra = {} if self.C == 1.0 else {"C": self.C}
        self.model_ = LogisticRegression(max_iter=1000, **extra).fit(self.woe(train), np.asarray(y))
        return self

    @property
    def coefficients(self) -> pd.Series:
        return pd.Series(self.model_.coef_[0], index=self.variables)

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        """Probability of default."""
        return self.model_.predict_proba(self.woe(df))[:, 1]

    # 4. points
    def points(self, df: pd.DataFrame) -> pd.DataFrame:
        """Points of each variable for each loan; the row sum is the score."""
        m = len(self.variables)
        woe = self.woe(df)
        beta0 = self.model_.intercept_[0]
        pts = pd.DataFrame(index=df.index)
        for v in self.variables:
            pts[v] = -(self.coefficients[v] * woe[v] + beta0 / m) * self.factor + self.offset / m
        return pts

    def score(self, df: pd.DataFrame) -> np.ndarray:
        return self.points(df).sum(axis=1).to_numpy()

    def table(self) -> pd.DataFrame:
        """The scorecard: one row per bin with its WoE, share of loans, default rate and points."""
        m = len(self.variables)
        beta0 = self.model_.intercept_[0]
        rows = []
        for v in self.variables:
            bt = self.binning.get_binned_variable(v).binning_table.build()
            bt = bt[~bt["Bin"].astype(str).isin(["", "nan"]) & (bt.index != "Totals")]
            for _, r in bt.iterrows():
                if r["Count"] == 0:
                    continue
                pts = -(self.coefficients[v] * r["WoE"] + beta0 / m) * self.factor + self.offset / m
                rows.append((v, str(r["Bin"]), int(r["Count"]), r["Count (%)"], r["Event rate"], r["WoE"], pts))
        return pd.DataFrame(rows, columns=["variable", "bin", "n_loans", "share", "default_rate", "woe", "points"])
