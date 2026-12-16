import numpy as np
import pandas as pd
import pytest

from ml.data import clean, company_group, parse_employees, risk_tier
from ml.features import EXCLUDED, FEATURES, model_input

RAW = pd.DataFrame([{
    "Symbol": "GOOGL", "Name": "Alphabet Inc. Class A", "Address": "x", "Sector": None, "Industry": "Internet",
    "Full Time Employees": "182,502", "Description": "Search and ads.", "Total ESG Risk score": "24.5",
    "Environment Risk Score": "1", "Governance Risk Score": "2", "Social Risk Score": "3",
    "Controversy Level": "High Controversy Level", "Controversy Score": "N/A",
    "ESG Risk Percentile": "50th percentile", "ESG Risk Level": "Medium",
}])


@pytest.mark.parametrize("raw, expected", [("3,157", 3157.0), (" 70000 ", 70000.0), (12, 12.0)])
def test_parse_employees(raw, expected):
    assert parse_employees(raw) == expected


@pytest.mark.parametrize("raw", [None, np.nan, "", "n/a"])
def test_parse_employees_missing(raw):
    assert np.isnan(parse_employees(raw))


def test_share_classes_share_a_group():
    assert company_group("Alphabet Inc. Class A") == company_group("Alphabet Inc. Class C")


def test_clean_renames_and_coerces():
    df = clean(RAW)
    row = df.iloc[0]
    assert row["sector"] == "Unknown"
    assert row["employees"] == 182502
    assert row["total_esg_risk_score"] == 24.5
    assert np.isnan(row["controversy_score"])
    assert row["controversy_level"] == "High"


def test_model_input_excludes_provider_outputs():
    columns = set(model_input(clean(RAW)).columns)
    assert columns == set(FEATURES)
    assert not columns & set(EXCLUDED)


@pytest.mark.parametrize("score, tier", [(10, "Low"), (20, "Low"), (20.1, "Medium"), (30, "Medium"), (30.1, "High")])
def test_risk_tier(score, tier):
    assert risk_tier(score) == tier
