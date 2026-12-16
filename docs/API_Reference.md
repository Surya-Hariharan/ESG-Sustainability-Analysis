# API reference

The default server origin is `http://127.0.0.1:8000`. The JSON OpenAPI schema is at `/openapi.json`. Interactive Swagger and ReDoc are at `/api/docs` and `/api/redoc` outside production. JSON request bodies use `Content-Type: application/json`.

## System

| Method and path | Response |
| --- | --- |
| `GET /` | API name, version, and links to the main endpoints. |
| `GET /health` | Version, environment, database status and cache status. Top-level status reflects the database connectivity check. A degraded response can still use HTTP 200. |

## Analytics

| Method and path | Parameters and behavior |
| --- | --- |
| `GET /api/analytics/companies/top` | `limit` defaults to 10 and accepts 1–100. Returns companies in ascending total ESG risk score. |
| `GET /api/analytics/sectors/average` | Returns sector means and the number of scored companies contributing to each mean. Sorted by ascending mean. |
| `GET /api/analytics/companies/high-controversy` | `min_score` defaults to 50 and accepts 0–100. Returns rows scoring at or above the threshold, highest first. For the raw snapshot use, for example, `min_score=4`. |
| `GET /api/analytics/companies/{symbol}` | Case-insensitive ticker lookup. Returns 404 for an unknown symbol. |
| `GET /api/analytics/companies/search` | Designed for `q` (1–100 characters), optional `sector` and `limit` (default 20, range 1–100). Currently shadowed by `/{symbol}`, which handles the request as ticker `search`. |
| `GET /api/analytics/utilities/peers` | Optional `year`. Returns the available years, source URLs, company filings links, attribution records, attributed emissions and the peer median. Defaults to the latest year in the local snapshot. Returns 404 for a year absent from the snapshot or 503 if the snapshot is unavailable. [Utilities pilot](Utility_Pilot.md) |

Company ranking and search rows contain `symbol`, `name`, `sector`, and `total_esg_risk_score`. Sector rows contain `sector`, `avg_esg_score`, and `company_count`. Controversy rows contain `symbol`, `name`, `controversy_score`, and `controversy_level`. Details add `industry`, the environmental, social and governance risk scores, controversy fields, and `esg_risk_level`. Optional measurements in detail can be null. Ranking and controversy response schemas require some fields that can be null in PostgreSQL. A data import should validate the fields used in these views.

## Predictions

| Method and path | Behavior |
| --- | --- |
| `POST /api/predict/` | Scores one input. The trailing slash is the registered route. |
| `POST /api/predict/batch` | Accepts `{"items": [...]}` with up to 1,000 inputs. Returns `predictions` and `count`. Items are processed one at a time. |
| `GET /api/predict/model/info` | Reports model loading status and, when loaded, fields such as feature count, device, classes, and recorded test accuracy. |

Example single prediction request

```json
{
  "environment_risk_score": 8.5,
  "social_risk_score": 10.1,
  "governance_risk_score": 7.2,
  "controversy_score": 2,
  "full_time_employees": 4000
}
```

The four score fields accept 0–100 and the employee count is a non-negative integer. A successful response exposes `risk_level`, `confidence`, and a `probabilities` object. The service uses softmax and selects the highest-probability class. The released model's feature mapping and probability labels are incorrect. HTTP 200 and a loaded model status can occur even with invalid risk outputs. [Model design and evaluation](Model_Design.md)

## Agents and news

| Method and path | Request or parameters | Response |
| --- | --- | --- |
| `POST /api/agents/chat` | Required `message` and optional ticker `company` and `history` entries with `role` and `content`. | `success`, `response`, `company`, and normally `model`. Provider failures can use HTTP 200 with `success: false`. |
| `POST /api/agents/analyze-company` | Required `symbol`. Defaults are `days_back: 30`, `include_news: true`, and `include_prediction: true`. The route currently ignores `include_prediction`. | `success`, `company`, `news_count`, and `analysis` with `news_analysis`, `model_interpretation`, `synthesis`, and a conversation log. |
| `GET /api/agents/company-news/{symbol}` | Optional `days`, default 30. An unknown ticker returns 404. | Company name, symbol, articles, and keyword-based ESG signals. |
| `GET /api/agents/sector-insights/{sector}` | Optional `days`, default 7. | Sector name, a news summary, and up to five returned articles. |
| `GET /api/agents/status` | No request parameters. | `groq_available`, `model`, and `status`. Reports local key configuration rather than testing provider connectivity. |

An empty news list can represent either no results or an upstream error. The analysis endpoint can return a stored risk label in its model-interpretation response. General input validation errors use HTTP 422. An unavailable model yields 503 on prediction calls. Backend exceptions can produce 500.
