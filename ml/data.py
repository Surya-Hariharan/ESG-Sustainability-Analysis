"""Load and clean the ESG snapshot. Used by training and by the API."""

from pathlib import Path
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "raw" / "dataset.csv"
TARGET = "total_esg_risk_score"

COLUMNS = {
    "Symbol": "symbol",
    "Name": "name",
    "Address": "address",
    "Sector": "sector",
    "Industry": "industry",
    "Full Time Employees": "employees",
    "Description": "description",
    "Total ESG Risk score": "total_esg_risk_score",
    "Environment Risk Score": "environment_risk_score",
    "Social Risk Score": "social_risk_score",
    "Governance Risk Score": "governance_risk_score",
    "Controversy Level": "controversy_level",
    "Controversy Score": "controversy_score",
    "ESG Risk Percentile": "esg_risk_percentile",
    "ESG Risk Level": "esg_risk_level",
}
NUMERIC = [
    "total_esg_risk_score",
    "environment_risk_score",
    "social_risk_score",
    "governance_risk_score",
    "controversy_score",
]


def parse_employees(value) -> float:
    """'3,157' -> 3157.0; blanks and junk -> NaN."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan
    digits = re.sub(r"[^\d]", "", str(value))
    return float(digits) if digits else np.nan


def company_group(name: str) -> str:
    """Strip share-class suffixes so GOOG/GOOGL land in the same CV group."""
    return re.sub(r"\s+class\s+[a-z]$", "", str(name).strip().lower())


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.rename(columns=COLUMNS)[list(COLUMNS.values())].copy()
    df["employees"] = df["employees"].map(parse_employees)
    for column in NUMERIC:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    for column in ("sector", "industry"):
        df[column] = df[column].fillna("Unknown").astype(str).str.strip()
    df["description"] = df["description"].fillna("").astype(str)
    df["controversy_level"] = df["controversy_level"].str.replace(" Controversy Level", "", regex=False)
    df["group"] = df["name"].map(company_group)
    return df.drop_duplicates("symbol").reset_index(drop=True)


def load_dataset(path: Path = DATA_PATH) -> pd.DataFrame:
    if not Path(path).exists():
        raise FileNotFoundError(f"Dataset not found at {path}. Place the ESG CSV there (see data/README.md).")
    return clean(pd.read_csv(path))


def risk_tier(score: float) -> str:
    """Provider thresholds: Low <= 20, Medium <= 30, High above (Negligible/Severe folded in)."""
    if score <= 20:
        return "Low"
    if score <= 30:
        return "Medium"
    return "High"
