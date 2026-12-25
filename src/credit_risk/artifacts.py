"""Save and reload predictions and fitted models between notebooks.

Everything goes to data/processed/, which is not tracked by git.
"""
import joblib
import pandas as pd

from credit_risk.db import PROCESSED

PRED_DIR = PROCESSED / "predictions"
MODEL_DIR = PROCESSED / "models"


def save_predictions(name: str, ids, split, **columns) -> None:
    """One row per loan: id, split and one column per quantity (probability, score...)."""
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"id": list(ids), "split": list(split), **columns}).to_parquet(PRED_DIR / f"{name}.parquet", index=False)


def load_predictions(name: str) -> pd.DataFrame:
    return pd.read_parquet(PRED_DIR / f"{name}.parquet")


def save_model(name: str, model) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_DIR / f"{name}.joblib")


def load_model(name: str):
    return joblib.load(MODEL_DIR / f"{name}.joblib")
