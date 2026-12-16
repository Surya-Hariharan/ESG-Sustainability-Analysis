"""Loads the dataset, trained model and model card once, and answers queries from memory."""

import json
import logging

import joblib
import numpy as np
import pandas as pd
import sklearn

from ml.data import TARGET, load_dataset, risk_tier
from ml.features import model_input
from ml.train import CARD_PATH, MODEL_PATH, OOF_PATH

logger = logging.getLogger(__name__)
COMPONENTS = ["environment_risk_score", "social_risk_score", "governance_risk_score"]


def _round(value, digits=2):
    return None if value is None or pd.isna(value) else round(float(value), digits)


class RiskModel:
    def __init__(self):
        if not MODEL_PATH.exists():
            raise RuntimeError("No trained model found. Run `python -m ml.train` from the repository root first.")
        self.pipeline = joblib.load(MODEL_PATH)
        self.card = json.loads(CARD_PATH.read_text())
        if self.card["sklearn_version"] != sklearn.__version__:
            logger.warning("Model trained with scikit-learn %s, running %s", self.card["sklearn_version"], sklearn.__version__)
        self.low, self.high = self.card["interval"]["low"], self.card["interval"]["high"]
        self.companies = self._build_companies(load_dataset())
        rated = self.companies[self.companies["rated"]]
        self.sector_average = rated.groupby("sector")[TARGET].mean().to_dict()

    def _build_companies(self, df: pd.DataFrame) -> pd.DataFrame:
        # Rated companies show their out-of-fold prediction (never seen in training); unrated get an estimate.
        oof = pd.read_csv(OOF_PATH).set_index("symbol")["predicted"]
        df["rated"] = df[TARGET].notna()
        df["predicted"] = df["symbol"].map(oof)
        unrated = ~df["rated"]
        if unrated.any():
            df.loc[unrated, "predicted"] = self.pipeline.predict(model_input(df[unrated]))
        df["residual"] = df[TARGET] - df["predicted"]
        df["predicted_tier"] = df["predicted"].map(risk_tier)
        return df

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self.pipeline.predict(model_input(frame))

    def predict_one(self, sector, industry, employees, description) -> dict:
        frame = pd.DataFrame([{"sector": sector, "industry": industry,
                               "employees": np.nan if employees is None else employees, "description": description}])
        score = float(self.predict(frame)[0])
        return {"score": round(score, 2), "low": round(max(score + self.low, 0), 2), "high": round(score + self.high, 2),
                "tier": risk_tier(score), "sector_average": _round(self.sector_average.get(sector))}

    def company_rows(self, q: str = "", sector: str = "") -> list[dict]:
        df = self.companies
        if q:
            mask = df["symbol"].str.contains(q, case=False, regex=False) | df["name"].str.contains(q, case=False, regex=False)
            df = df[mask]
        if sector:
            df = df[df["sector"] == sector]
        return [self._row(r) for r in df.sort_values("symbol").itertuples()]

    def company(self, symbol: str) -> dict | None:
        match = self.companies[self.companies["symbol"].str.upper() == symbol.upper()]
        if match.empty:
            return None
        row = match.iloc[0]
        detail = self._row(next(match.itertuples()))
        detail.update({
            "industry": row["industry"], "employees": _round(row["employees"], 0), "description": row["description"],
            **{c: _round(row[c]) for c in COMPONENTS},
            "controversy_level": None if pd.isna(row["controversy_level"]) else row["controversy_level"],
            "interval": [round(row["predicted"] + self.low, 2), round(row["predicted"] + self.high, 2)],
        })
        return detail

    def _row(self, r) -> dict:
        return {
            "symbol": r.symbol, "name": r.name, "sector": r.sector, "industry": r.industry, "rated": bool(r.rated),
            "actual": _round(getattr(r, TARGET)), "actual_tier": risk_tier(getattr(r, TARGET)) if r.rated else None,
            "predicted": _round(r.predicted), "predicted_tier": r.predicted_tier, "residual": _round(r.residual),
        }

    def insights(self) -> dict:
        df = self.companies
        rated = df[df["rated"]]
        by_sector = (
            rated.groupby("sector")
            .agg(count=(TARGET, "size"), mean=(TARGET, "mean"), environment=(COMPONENTS[0], "mean"),
                 social=(COMPONENTS[1], "mean"), governance=(COMPONENTS[2], "mean"))
            .round(2).reset_index().sort_values("mean", ascending=False)
        )
        unrated_by_sector = df[~df["rated"]].groupby("sector").size().to_dict()
        by_sector["unrated"] = by_sector["sector"].map(unrated_by_sector).fillna(0).astype(int)
        size_band = pd.qcut(rated["employees"], 4, labels=["Smallest 25%", "Lower-mid 25%", "Upper-mid 25%", "Largest 25%"])
        controversy = rated["controversy_score"].fillna(0).astype(int)
        return {
            "coverage": {"companies": len(df), "rated": int(df["rated"].sum()), "unrated": int((~df["rated"]).sum()),
                         "sectors": int(df.loc[df["sector"] != "Unknown", "sector"].nunique()),
                         "industries": int(df.loc[df["industry"] != "Unknown", "industry"].nunique())},
            "average_score": round(float(rated[TARGET].mean()), 2),
            "by_sector": by_sector.to_dict("records"),
            "tier_counts": rated[TARGET].map(risk_tier).value_counts().reindex(["Low", "Medium", "High"], fill_value=0).to_dict(),
            "controversy_counts": {str(k): int(v) for k, v in controversy.value_counts().sort_index().items()},
            "risk_by_controversy": rated.groupby(controversy)[TARGET].mean().round(2).rename(index=str).to_dict(),
            "risk_by_size": rated.groupby(size_band, observed=True)[TARGET].mean().round(2).rename(index=str).to_dict(),
            "industries": (df.groupby("sector")["industry"].apply(lambda s: sorted(s.unique())).to_dict()),
        }
