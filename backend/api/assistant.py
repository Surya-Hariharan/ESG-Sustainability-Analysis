from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query, Request
from pydantic import BaseModel, Field, StringConstraints
from starlette.concurrency import run_in_threadpool

from ..security import limiter
from ..services.company_research import company_research
from ..services.database import db_service
from ..services.groq_service import groq_service
from ..services.news_service import news_service

router = APIRouter(prefix="/api/agents", tags=["Research assistant"])
Ticker = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16)]
MessageText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class CompanyAnalysisRequest(BaseModel):
    symbol: Ticker
    days_back: int = Field(30, ge=1, le=90)
    include_news: bool = True
    include_prediction: bool = Field(True, deprecated=True)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: MessageText


class ChatRequest(BaseModel):
    message: MessageText
    company: Ticker | None = None
    history: list[ChatMessage] | None = Field(None, max_length=6)


async def find_company(symbol: str):
    company = await run_in_threadpool(db_service.get_company_by_symbol, symbol)
    if company is None:
        raise HTTPException(404, "Company not found.")
    return company


@router.post("/analyze-company")
@limiter.limit("5/minute")
async def analyze_company(request: Request, payload: CompanyAnalysisRequest):
    company = await find_company(payload.symbol)
    articles = []
    if payload.include_news:
        articles = await news_service.fetch_company_news(company["name"], days_back=payload.days_back)
    analysis = company_research.summarize(
        company_name=company["name"],
        company_data=company,
        news_articles=articles,
    )
    return {"success": True, "company": company, "news_count": len(articles), "analysis": analysis}


@router.get("/company-news/{symbol}")
@limiter.limit("10/minute")
async def get_company_news(
    request: Request,
    symbol: str = Path(min_length=1, max_length=16),
    days: int = Query(30, ge=1, le=90),
):
    company = await find_company(symbol)
    articles = await news_service.fetch_company_news(company["name"], days_back=days)
    return {
        "company": company["name"],
        "symbol": company["symbol"],
        "articles": articles,
        "signals": news_service.extract_esg_signals(articles),
    }


@router.get("/sector-insights/{sector}")
@limiter.limit("10/minute")
async def get_sector_insights(
    request: Request,
    sector: str = Path(min_length=1, max_length=100),
    days: int = Query(7, ge=1, le=90),
):
    articles = await news_service.fetch_sector_news(sector, days_back=days)
    return {
        "sector": sector,
        "news_summary": news_service.extract_esg_signals(articles),
        "recent_articles": articles[:5],
    }


@router.post("/chat")
@limiter.limit("10/minute")
async def chat_with_agents(request: Request, payload: ChatRequest):
    company = None
    if payload.company and groq_service.is_available():
        company = await find_company(payload.company)
    result = await groq_service.chat(
        message=payload.message,
        company_data=company,
        chat_history=[message.model_dump() for message in payload.history or []],
    )
    return {
        "success": not result.get("error", False),
        "response": result.get("response", "No response generated."),
        "company": payload.company,
        "model": result.get("model", "groq"),
    }


@router.get("/status")
def get_agent_status():
    ready = groq_service.is_available()
    return {
        "groq_available": ready,
        "model": groq_service.model if ready else None,
        "status": "ready" if ready else "api_key_missing",
    }
