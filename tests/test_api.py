import pandas as pd
import pytest

from ml.train import MODEL_PATH

pytestmark = pytest.mark.skipif(not MODEL_PATH.exists(), reason="Run `python -m ml.train` first")

SAMPLE = {
    "sector": "Energy",
    "industry": "Oil & Gas Integrated",
    "employees": 60000,
    "description": "Explores for, produces and refines crude oil and natural gas worldwide.",
}


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from backend.main import app

    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize("path", ["/health", "/api/insights", "/api/companies", "/api/model", "/api/companies/AAPL"])
def test_get_endpoints(client, path):
    assert client.get(path).status_code == 200


def test_unknown_company_is_404(client):
    assert client.get("/api/companies/NOPE").status_code == 404


def test_predict_matches_offline_pipeline(client):
    import joblib

    offline = joblib.load(MODEL_PATH).predict(pd.DataFrame([SAMPLE]))[0]
    body = client.post("/api/predict", json=SAMPLE).json()
    assert body["score"] == pytest.approx(offline, abs=0.01)
    assert body["low"] < body["score"] < body["high"]
    assert body["tier"] == "High"


def test_predict_validates_input(client):
    assert client.post("/api/predict", json={**SAMPLE, "description": "short"}).status_code == 422
    assert client.post("/api/predict", json={**SAMPLE, "employees": -1}).status_code == 422


def test_rated_companies_use_out_of_fold_predictions(client):
    rows = client.get("/api/companies").json()
    oof = pd.read_csv(MODEL_PATH.parent / "oof_predictions.csv").set_index("symbol")["predicted"]
    rated = [r for r in rows if r["rated"]]
    assert len(rated) == len(oof)
    assert all(r["predicted"] == pytest.approx(oof[r["symbol"]], abs=0.01) for r in rated)
    assert all(r["predicted"] is not None for r in rows if not r["rated"])
