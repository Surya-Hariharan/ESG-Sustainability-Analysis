from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..security import limiter
from ..services.risk_model import get_risk_model

router = APIRouter(prefix="/api/predict", tags=["Risk predictions"])


class PredictionRequest(BaseModel):
    environment_risk_score: float = Field(ge=0, le=100)
    social_risk_score: float = Field(ge=0, le=100)
    governance_risk_score: float = Field(ge=0, le=100)
    controversy_score: float = Field(ge=0, le=100)
    full_time_employees: int = Field(ge=0, le=2_147_483_647)


class Prediction(BaseModel):
    risk_level: str
    confidence: float
    probabilities: dict[str, float]


class BatchPredictionRequest(BaseModel):
    items: list[PredictionRequest] = Field(max_length=1000)


class BatchPredictionResponse(BaseModel):
    predictions: list[Prediction]
    count: int


def predict(items: list[PredictionRequest]):
    model = get_risk_model()
    if model.model is None:
        raise HTTPException(503, model.info["message"])
    return model.predict([item.model_dump() for item in items])


@router.post("/", response_model=Prediction, include_in_schema=False)
@router.post("", response_model=Prediction)
@limiter.limit("20/minute")
def predict_risk(request: Request, payload: PredictionRequest):
    return predict([payload])[0]


@router.post("/batch", response_model=BatchPredictionResponse)
@limiter.limit("5/minute")
def predict_batch(request: Request, payload: BatchPredictionRequest):
    predictions = predict(payload.items)
    return {"predictions": predictions, "count": len(predictions)}


@router.get("/model/info")
def get_model_info():
    return get_risk_model().info
