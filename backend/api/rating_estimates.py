from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from ..security import limiter
from ..services.rating_rule import BOUNDARY_TOLERANCE, LOW_MAX, MEDIUM_MAX, estimate_rating

router = APIRouter(prefix="/api/rating", tags=["Rating estimate"])


class RatingRequest(BaseModel):
    environment_risk_score: float = Field(ge=0, le=100)
    social_risk_score: float = Field(ge=0, le=100)
    governance_risk_score: float = Field(ge=0, le=100)


class RatingEstimate(BaseModel):
    total_score: float
    risk_level: str
    near_boundary: bool


@router.post("/estimate", response_model=RatingEstimate)
@limiter.limit("60/minute")
def estimate(request: Request, payload: RatingRequest):
    return estimate_rating(
        payload.environment_risk_score, payload.social_risk_score, payload.governance_risk_score
    ).__dict__


@router.get("/rule")
def rule():
    return {
        "formula": "total = environment + social + governance",
        "tiers": {"Low": f"<= {LOW_MAX}", "Medium": f"<= {MEDIUM_MAX}", "High": f"> {MEDIUM_MAX}"},
        "boundary_tolerance": BOUNDARY_TOLERANCE,
    }
