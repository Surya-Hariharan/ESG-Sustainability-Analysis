"""Summarize source ratings and retrieved news for a company."""

from datetime import datetime, timezone

from .news_service import news_service


class CompanyResearch:
    def summarize(self, company_name: str, company_data: dict, news_articles: list[dict]):
        signals = news_service.extract_esg_signals(news_articles)
        news = {
            "summary": f"{len(news_articles)} matching news articles were retrieved." if news_articles
                       else "No news articles were available for this analysis.",
            "signals": signals,
            "articles": news_articles[:5],
        }
        level = company_data.get("esg_risk_level")
        rating = {
            "source": "company_snapshot",
            "risk_level": level,
            "confidence": None,
            "probabilities": None,
            "explanation": f"The company snapshot records a {level} risk rating." if level
                           else "The company snapshot has no recorded risk rating.",
        }
        synthesis = {"summary": f"{rating['explanation']} {news['summary']}"}
        return {
            "company": company_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agents": {
                "news_analysis": news,
                "model_interpretation": rating,
                "synthesis": synthesis,
            },
            "conversation_log": [news, rating, synthesis],
        }


company_research = CompanyResearch()
