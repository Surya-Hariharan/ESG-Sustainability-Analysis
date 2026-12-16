"""Train and evaluate the cold-start ESG risk model.

Question: can public profile information (sector, industry, size, business description) estimate a
company's Total ESG Risk score better than the sector average?

Run from the repository root:  python -m ml.train
"""

from datetime import datetime, timezone
import hashlib
import json

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import GridSearchCV, GroupKFold

from .data import DATA_PATH, ROOT, TARGET, load_dataset, risk_tier
from .features import EXCLUDED, FEATURES, model_input
from .models import BASELINES, candidates

MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "esg_risk_model.joblib"
CARD_PATH = MODEL_DIR / "model_card.json"
OOF_PATH = MODEL_DIR / "oof_predictions.csv"

N_SPLITS, N_REPEATS = 5, 3
TIERS = ["Low", "Medium", "High"]


def fit(model, X, y, groups):
    """Tuned models need the groups for their inner CV; baselines do not."""
    if isinstance(model, GridSearchCV):
        return model.fit(X, y, groups=groups)
    return model.fit(X, y)


def cross_validate(model, X, y, groups):
    """Repeated grouped K-fold. Returns per-fold metrics, mean out-of-fold predictions and feature importance."""
    folds, oof_sum = [], np.zeros(len(y))
    importance = {feature: [] for feature in FEATURES}
    rng = np.random.default_rng(0)
    for repeat in range(N_REPEATS):
        splitter = GroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=repeat)
        for train, test in splitter.split(X, y, groups):
            fitted = fit(clone(model), X.iloc[train], y[train], groups[train])
            pred = fitted.predict(X.iloc[test])
            oof_sum[test] += pred
            mae = mean_absolute_error(y[test], pred)
            folds.append({
                "mae": mae,
                "rmse": root_mean_squared_error(y[test], pred),
                "r2": r2_score(y[test], pred),
            })
            # Permutation importance on the held-out fold: how much MAE worsens when one input is shuffled.
            for feature in FEATURES:
                shuffled = X.iloc[test].copy()
                shuffled[feature] = rng.permutation(shuffled[feature].to_numpy())
                importance[feature].append(mean_absolute_error(y[test], fitted.predict(shuffled)) - mae)
    summary = {
        metric: {"mean": float(np.mean([f[metric] for f in folds])), "std": float(np.std([f[metric] for f in folds]))}
        for metric in ("mae", "rmse", "r2")
    }
    return summary, oof_sum / N_REPEATS, {k: float(np.mean(v)) for k, v in importance.items()}


def interval_coverage(residuals, groups):
    """Honest check of the 80% band: quantiles from four folds' residuals, coverage measured on the fifth."""
    hits = []
    for train, test in GroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=0).split(residuals, groups=groups):
        low, high = np.quantile(residuals[train], [0.1, 0.9])
        hits.extend((residuals[test] >= low) & (residuals[test] <= high))
    return float(np.mean(hits))


def tier_metrics(y_true, y_pred):
    true_tiers = [risk_tier(v) for v in y_true]
    pred_tiers = [risk_tier(v) for v in y_pred]
    return {
        "labels": TIERS,
        "accuracy": float(accuracy_score(true_tiers, pred_tiers)),
        "macro_f1": float(f1_score(true_tiers, pred_tiers, labels=TIERS, average="macro")),
        "high_recall": float(recall_score(true_tiers, pred_tiers, labels=["High"], average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(true_tiers, pred_tiers, labels=TIERS).tolist(),
    }


def top_terms(pipeline, n=12):
    """Largest Ridge coefficients on description terms: words linked to higher or lower risk."""
    features = pipeline.named_steps["features"]
    names = features.get_feature_names_out()
    coefs = pipeline.named_steps["model"].coef_
    terms = pd.Series(coefs, index=names)
    terms = terms[terms.index.str.startswith("text__")].rename(lambda s: s.removeprefix("text__"))
    order = terms.sort_values()
    return {
        "higher_risk": [{"term": t, "weight": round(float(w), 3)} for t, w in order[::-1][:n].items()],
        "lower_risk": [{"term": t, "weight": round(float(w), 3)} for t, w in order[:n].items()],
    }


def main():
    df = load_dataset()
    rated = df[df[TARGET].notna()].reset_index(drop=True)
    X, y, groups = model_input(rated), rated[TARGET].to_numpy(), rated["group"].to_numpy()
    assert not set(EXCLUDED) & set(X.columns), "Leakage: an excluded column reached the model input"

    print(f"Rated companies: {len(rated)} of {len(df)} | CV: {N_REPEATS}x repeated {N_SPLITS}-fold GroupKFold\n")
    results, oof, importances = {}, {}, {}
    for name, model in candidates().items():
        results[name], oof[name], importances[name] = cross_validate(model, X, y, groups)
        m = results[name]
        print(f"{name:<32} MAE {m['mae']['mean']:5.2f} +/- {m['mae']['std']:.2f}   "
              f"RMSE {m['rmse']['mean']:5.2f}   R2 {m['r2']['mean']:+.3f}")

    chosen = min(results, key=lambda n: results[n]["mae"]["mean"])
    sector_mae = results["Sector mean"]["mae"]["mean"]
    chosen_mae = results[chosen]["mae"]["mean"]
    beats_baseline = chosen not in BASELINES
    print(f"\nSelected: {chosen} (MAE {chosen_mae:.2f} vs sector mean {sector_mae:.2f}, "
          f"{100 * (sector_mae - chosen_mae) / sector_mae:.1f}% lower)")
    if not beats_baseline:
        print("Warning: no learned model beat the naive baselines.")

    # Honest error profile from out-of-fold predictions (never in-sample).
    residuals = y - oof[chosen]
    low, high = np.quantile(residuals, [0.1, 0.9])
    coverage = interval_coverage(residuals, groups)
    by_sector = (
        pd.DataFrame({"sector": rated["sector"], "abs_error": np.abs(residuals), "sector_abs_error": np.abs(y - oof["Sector mean"])})
        .groupby("sector")
        .agg(count=("abs_error", "size"), mae=("abs_error", "mean"), sector_mean_mae=("sector_abs_error", "mean"))
        .round(2).reset_index().sort_values("mae").to_dict("records")
    )
    tiers = tier_metrics(y, oof[chosen])
    print(f"Tier from predicted score: accuracy {tiers['accuracy']:.2f}, macro-F1 {tiers['macro_f1']:.2f}, "
          f"High recall {tiers['high_recall']:.2f}")
    print(f"80% prediction interval: [{low:+.1f}, {high:+.1f}] points, held-out coverage {coverage:.2f}")

    # Refit on all rated companies; save the tuned pipeline itself, not the search wrapper.
    final = fit(candidates()[chosen], X, y, groups)
    best_params = getattr(final, "best_params_", {})
    final = getattr(final, "best_estimator_", final)
    ridge = fit(candidates()["Ridge regression"], X, y, groups).best_estimator_

    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(final, MODEL_PATH)
    pd.DataFrame({
        "symbol": rated["symbol"], "actual": y, "predicted": oof[chosen].round(2),
    }).to_csv(OOF_PATH, index=False)

    card = {
        "problem": "Estimate a company's Total ESG Risk score (lower is better) from public profile data only, "
                   "so companies without a provider rating can be screened.",
        "target": TARGET,
        "model": chosen,
        "hyperparameters": {k.removeprefix("model__"): v for k, v in best_params.items()},
        "beats_sector_baseline": beats_baseline,
        "improvement_vs_sector_mean": round((sector_mae - chosen_mae) / sector_mae, 4),
        "features": FEATURES,
        "excluded_features": EXCLUDED,
        "data": {"companies": int(len(df)), "rated": int(len(rated)), "unrated": int(len(df) - len(rated)),
                 "target_mean": float(y.mean()), "target_std": float(y.std())},
        "validation": f"{N_REPEATS}x repeated {N_SPLITS}-fold GroupKFold grouped by company (share classes kept "
                      "together); hyperparameters tuned with inner 3-fold GroupKFold on training folds only.",
        "candidates": [{"name": n, "baseline": n in BASELINES, **{k: {s: round(v, 4) for s, v in m.items()}
                        for k, m in results[n].items()}} for n in results],
        "tier_metrics": tiers,
        "interval": {"level": 0.8, "low": round(float(low), 2), "high": round(float(high), 2), "coverage": round(coverage, 3)},
        "error_by_sector": by_sector,
        "feature_importance": {k: round(v, 3) for k, v in sorted(importances[chosen].items(), key=lambda kv: -kv[1])},
        "top_terms": top_terms(ridge),
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "data_sha256": hashlib.sha256(DATA_PATH.read_bytes()).hexdigest(),
    }
    CARD_PATH.write_text(json.dumps(card, indent=2))
    print(f"\nSaved {MODEL_PATH.relative_to(ROOT)}, {CARD_PATH.relative_to(ROOT)}, {OOF_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
