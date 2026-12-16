from datetime import datetime, timedelta, timezone
import logging

import httpx

from ..settings import settings

logger = logging.getLogger(__name__)

ESG_TERMS = ("ESG", "sustainability", "carbon", "emissions", "governance", "climate")
TOPICS = {
    "environmental": ("carbon", "emissions", "climate", "renewable", "pollution"),
    "social": ("diversity", "labor", "community", "safety", "human rights"),
    "governance": ("board", "ethics", "compliance", "transparency", "corruption"),
}


class NewsService:
    async def fetch_company_news(self, company_name: str, days_back: int = 30) -> list[dict]:
        return await self._search(company_name, days_back, "relevancy", 20)

    async def fetch_sector_news(self, sector: str, days_back: int = 7) -> list[dict]:
        return await self._search(sector, days_back, "publishedAt", 10)

    async def _search(self, entity: str, days_back: int, sort: str, limit: int) -> list[dict]:
        key = settings.NEWS_API_KEY
        if not key or key == "your_newsapi_key_here":
            return []
        query = entity.replace('"', '').strip()
        params = {
            "q": f'"{query}" AND ({" OR ".join(ESG_TERMS)})',
            "from": (datetime.now(timezone.utc) - timedelta(days=days_back)).date().isoformat(),
            "sortBy": sort,
            "language": "en",
            "pageSize": limit,
        }
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://newsapi.org/v2/everything", params=params, headers={"X-Api-Key": key}
                )
                response.raise_for_status()
                items = response.json().get("articles", [])
        except (httpx.HTTPError, ValueError):
            logger.warning("News provider request failed")
            return []
        return [{
            "title": article["title"],
            "description": article.get("description"),
            "url": article.get("url"),
            "source": (article.get("source") or {}).get("name"),
            "published_at": article.get("publishedAt"),
        } for article in items if article.get("title")]

    @staticmethod
    def extract_esg_signals(articles: list[dict]) -> dict:
        texts = [f"{article.get('title') or ''} {article.get('description') or ''}".lower() for article in articles]
        counts = {category: sum(any(term in text for term in terms) for text in texts) for category, terms in TOPICS.items()}
        return {
            "total_articles": len(articles),
            "environmental_mentions": counts["environmental"],
            "social_mentions": counts["social"],
            "governance_mentions": counts["governance"],
            "dominant_theme": max(counts, key=counts.get) if any(counts.values()) else "none",
            "recent_headlines": [article.get("title") for article in articles[:5]],
        }


news_service = NewsService()
