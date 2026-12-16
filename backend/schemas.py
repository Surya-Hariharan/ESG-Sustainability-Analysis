from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    sector: str = Field(min_length=1, max_length=100)
    industry: str = Field(min_length=1, max_length=100)
    employees: float | None = Field(default=None, ge=0, le=5_000_000)
    description: str = Field(min_length=20, max_length=5000)


class Prediction(BaseModel):
    score: float
    low: float
    high: float
    tier: str
    sector_average: float | None
