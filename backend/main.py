"""FastAPI app: serves dataset insights, company estimates, the model card and live predictions."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from .model import RiskModel
from .schemas import Prediction, PredictRequest
from .settings import CORS_ORIGINS

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = RiskModel()
    yield


app = FastAPI(title="ESG Risk Estimator API", version="3.0.0", lifespan=lifespan, docs_url="/api/docs")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


def model(request: Request) -> RiskModel:
    return request.app.state.model


@app.get("/health")
def health(request: Request):
    card = model(request).card
    return {"status": "ok", "model": card["model"], "trained_at": card["trained_at"]}


@app.get("/api/insights")
def insights(request: Request):
    return model(request).insights()


@app.get("/api/companies")
def companies(request: Request, q: str = "", sector: str = ""):
    return model(request).company_rows(q.strip()[:50], sector)


@app.get("/api/companies/{symbol}")
def company(request: Request, symbol: str):
    detail = model(request).company(symbol)
    if detail is None:
        raise HTTPException(404, f"No company with symbol {symbol}")
    return detail


@app.get("/api/model")
def model_card(request: Request):
    return model(request).card


@app.post("/api/predict", response_model=Prediction)
def predict(request: Request, body: PredictRequest):
    return model(request).predict_one(body.sector, body.industry, body.employees, body.description)
