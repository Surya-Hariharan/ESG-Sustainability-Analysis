from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import BaseModel

from ..services.cache import cache_response
from ..services.database import db_service

router = APIRouter(prefix="/api/analytics", tags=["Company analytics"])


class CompanySummary(BaseModel):
    symbol: str
    name: str
    sector: str | None
    total_esg_risk_score: float | None


class SectorAverage(BaseModel):
    sector: str
    avg_esg_score: float
    company_count: int


class ControversyCompany(BaseModel):
    symbol: str
    name: str
    controversy_score: float
    controversy_level: str | None


class CompanyDetail(CompanySummary):
    industry: str | None
    environment_risk_score: float | None
    social_risk_score: float | None
    governance_risk_score: float | None
    controversy_score: float | None
    controversy_level: str | None
    esg_risk_level: str | None


@router.get("/companies/top", response_model=list[CompanySummary])
@cache_response("top_companies")
def get_top_companies(limit: int = Query(10, ge=1, le=100)):
    return db_service.get_top_companies(limit)


@router.get("/sectors/average", response_model=list[SectorAverage])
@cache_response("sector_averages")
def get_sector_averages():
    return db_service.get_sector_averages()


@router.get("/companies/high-controversy", response_model=list[ControversyCompany])
@cache_response("high_controversy")
def get_high_controversy_companies(min_score: float = Query(50, ge=0, le=100)):
    return db_service.get_high_controversy_companies(min_score)


@router.get("/companies/search", response_model=list[CompanySummary])
def search_companies(
    q: str = Query(min_length=1, max_length=100),
    sector: str | None = Query(None, max_length=100),
    limit: int = Query(20, ge=1, le=100),
):
    search = q.strip()
    if not search:
        raise HTTPException(422, "Enter a company name or ticker.")
    return db_service.search_companies(search, sector, limit)


@router.get("/companies/{symbol}", response_model=CompanyDetail)
@cache_response("company_detail")
def get_company_detail(symbol: str = Path(min_length=1, max_length=16)):
    company = db_service.get_company_by_symbol(symbol)
    if company is None:
        raise HTTPException(404, "Company not found.")
    return company
