from backend.services.company_research import company_research


def test_analysis_identifies_stored_ratings_and_links_news():
    result = company_research.summarize(
        company_name="Test Utility",
        company_data={"esg_risk_level": "Medium"},
        news_articles=[{
            "title": "Test renewable energy",
            "description": "Company invests in solar",
            "url": "https://example.test/news",
        }],
    )
    records = result["agents"]
    assert records["model_interpretation"]["source"] == "company_snapshot"
    assert records["model_interpretation"]["confidence"] is None
    assert records["news_analysis"]["signals"]["dominant_theme"] == "environmental"
    assert records["news_analysis"]["articles"][0]["url"] == "https://example.test/news"
