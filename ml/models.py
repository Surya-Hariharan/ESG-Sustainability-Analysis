"""Candidate models: naive baselines and learned regressors, all with the same fit/predict interface."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline

from .features import build_preprocessor


class GroupMeanRegressor(BaseEstimator, RegressorMixin):
    """Predict the mean target of the first matching group in `levels`, else the global mean.

    levels=() is the global mean; ("sector",) the sector mean; ("industry", "sector") falls back from
    industry to sector. Groups smaller than min_count are skipped.
    """

    def __init__(self, levels=(), min_count=3):
        self.levels = levels
        self.min_count = min_count

    def fit(self, X, y):
        y = pd.Series(np.asarray(y, dtype=float), index=X.index)
        self.global_mean_ = float(y.mean())
        self.means_ = {}
        for level in self.levels:
            stats = y.groupby(X[level]).agg(["mean", "count"])
            self.means_[level] = stats.loc[stats["count"] >= self.min_count, "mean"].to_dict()
        return self

    def predict(self, X):
        result = np.full(len(X), np.nan)
        for level in self.levels:
            mapped = X[level].map(self.means_[level]).to_numpy(dtype=float)
            result = np.where(np.isnan(result), mapped, result)
        return np.where(np.isnan(result), self.global_mean_, result)


def _tuned(pipeline: Pipeline, grid: dict) -> GridSearchCV:
    """Inner grouped CV picks hyperparameters on training folds only (nested CV when scored outside)."""
    return GridSearchCV(pipeline, grid, cv=GroupKFold(n_splits=3), scoring="neg_mean_absolute_error", n_jobs=-1)


def candidates() -> dict:
    ridge = Pipeline([("features", build_preprocessor()), ("model", Ridge())])
    boosting = Pipeline([
        ("features", build_preprocessor(text_components=40)),
        ("model", HistGradientBoostingRegressor(random_state=0, max_iter=300, l2_regularization=1.0)),
    ])
    return {
        "Global mean": GroupMeanRegressor(()),
        "Sector mean": GroupMeanRegressor(("sector",)),
        "Industry mean (sector fallback)": GroupMeanRegressor(("industry", "sector")),
        "Ridge regression": _tuned(ridge, {"model__alpha": [0.3, 1.0, 3.0, 10.0]}),
        "Gradient boosting": _tuned(boosting, {
            "model__learning_rate": [0.03, 0.1],
            "model__max_depth": [3, None],
        }),
    }


BASELINES = {"Global mean", "Sector mean", "Industry mean (sector fallback)"}
