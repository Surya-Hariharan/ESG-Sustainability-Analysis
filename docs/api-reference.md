# API reference

The local API runs at `http://127.0.0.1:8000`. In development, OpenAPI is at `/openapi.json`, Swagger at `/api/docs`, and ReDoc at `/api/redoc`. JSON requests use `Content-Type: application/json`. Validation errors return HTTP 422, oversized request bodies return 413, and rate-limited routes return 429.

## System

| Method and path | Response |
| --- | --- |
| `GET /` | Version and API links. |
| `GET /health` | Redis availability and PostgreSQL connectivity. `status` is `healthy` or `degraded`. A degraded response can still use HTTP 200. Rate limit is 20 requests per minute per client address. |

## Analytics

| Method and path | Behavior |
| --- | --- |
| `GET /api/analytics/companies/top` | `limit` defaults to 10 and accepts 1–100. Scored companies appear in ascending total ESG risk order. |
| `GET /api/analytics/companies/search` | Required literal name or ticker search `q` (1–100 characters), optional `sector`, and `limit` (1–100, default 20). Exact ticker matches appear first. Records with missing scores remain searchable. |
| `GET /api/analytics/companies/{symbol}` | Case-insensitive ticker lookup. An unknown symbol returns 404. |
| `GET /api/analytics/sectors/average` | Sector means and counts of the measured companies contributing to each mean. |
| `GET /api/analytics/companies/high-controversy` | `min_score` defaults to 50 and accepts 0–100. Use `min_score=4` for the historical 1–5 snapshot. |
| `GET /api/analytics/utilities/peers` | Optional `year`, with the latest pilot year as default. Returns the cohort, source links, facility records, attributed emissions, and peer median. Unknown years return 404. Missing snapshots return 503. [Pilot methodology](utility-pilot.md) |

Recorded scores and classifications can be null. Database availability errors return 503 with a generic message.

## Predictions

| Method and path | Behavior |
| --- | --- |
| `POST /api/predict` | Scores one input. The trailing-slash path remains accepted. The rate limit is 20 requests per minute. |
| `POST /api/predict/batch` | Accepts up to 1,000 entries under `items`. Returns `predictions` and `count`. The rate limit is 5 requests per minute. |
| `GET /api/predict/model/info` | Reports `loaded`, `not_loaded`, or `incompatible`. For a loaded checkpoint, returns its feature contract, classes, and available training metadata. |

A request uses `environment_risk_score`, `social_risk_score`, `governance_risk_score`, and `controversy_score` (all 0–100), plus `full_time_employees` (a non-negative integer up to 2,147,483,647). A valid model returns `risk_level`, `confidence`, and probabilities for the three canonical classes. A missing or incompatible artifact returns HTTP 503. [Checkpoint requirements](model-design.md)

## Research assistant

| Method and path | Behavior |
| --- | --- |
| `POST /api/agents/chat` | Requires `message` (up to 4,000 characters). Accepts an optional `company` ticker and up to six previous messages, each with an `assistant` or `user` role. Provider failures return a structured `success: false` response. |
| `POST /api/agents/analyze-company` | Requires `symbol`. `days_back` defaults to 30 (range 1–90); `include_news` defaults to true. Returns the recorded rating, optional article links, and a summary. The legacy `include_prediction` field is accepted as deprecated. |
| `GET /api/agents/company-news/{symbol}` | Returns articles and keyword counts for a company. Optional `days` defaults to 30 (range 1–90). |
| `GET /api/agents/sector-insights/{sector}` | Returns sector keyword counts and up to five articles. Optional `days` defaults to 7 (range 1–90). |
| `GET /api/agents/status` | Reports whether a Groq key is configured. |

Chat and news requests are limited to 10 per minute per client address, and company analysis is limited to 5. News may return an empty list when the provider is unavailable or returns no articles. The legacy response key `model_interpretation` identifies the rating source as `company_snapshot` and contains no model confidence.
