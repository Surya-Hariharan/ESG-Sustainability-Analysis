# Full-stack architecture

The live dashboard reads company ESG records from PostgreSQL through FastAPI. Offline notebooks produce a separate model artifact. NewsAPI and Groq add optional external context.

```mermaid
flowchart LR
    CSV["Raw ESG CSV"] -->|"Normalize and import"| DB[("PostgreSQL")]
    CSV --> EDA["EDA and preprocessing notebooks"]
    EDA --> ML["PyTorch training notebook"]
    ML --> Artifacts["Checkpoint, scaler, metadata"]
    UI["React dashboard"] -->|"Axios"| API["FastAPI"]
    UI --> Demo["Local slider average"]
    API -->|"Analytics and company context"| DB
    API -->|"Optional analytics cache"| Redis[("Redis")]
    API -->|"Prediction API"| Artifacts
    API -->|"News"| News["NewsAPI"]
    API -->|"Chat and synthesis"| Groq["Groq"]
```

## Frontend

| Route or component | Role |
| --- | --- |
| `/`, `/about` | Landing page and project information. |
| `/companies` | Requests up to 100 companies in ascending total ESG risk order, then filters that result locally by name or ticker. |
| `/sectors` | Renders aggregated sector means and company counts from the API. |
| `/controversies` | Renders records with a numeric controversy score of at least 50, sorted descending. This threshold fits some demo values, while the raw snapshot tops out at 5. |
| `/predictor` | A local three-input calculator. It rounds the arithmetic mean and labels values of 80 or more Low, 60–79 Medium, and below 60 High. |
| `Chatbot.tsx` | Sends chat messages and history to the assistant endpoint. |
| `services/api.ts` | Configures the Axios client, a 30-second timeout, and per-request cancellation for selected queries. |

The router uses browser history. If hosting the static Vite build, configure the host to serve `index.html` on direct requests to application routes. `VITE_API_URL` is compiled into the build.

## Backend

| Module | Role |
| --- | --- |
| [main.py](../backend/main.py) | Mounts routers, applies middleware, exposes API metadata and health, and closes the database pool at shutdown. |
| [database.py](../backend/services/database.py) | Opens a synchronous PostgreSQL pool at import. Uses parameterized values for analytic reads. |
| [analytics.py](../backend/routers/analytics.py) | Handles ranking, sector aggregation, company lookup, controversy filtering, and intended company search. |
| [cache.py](../backend/services/cache.py) | Uses Redis when reachable. Ranking, sector, controversy, and company detail responses have a 600-second TTL. Service runs uncached if Redis fails its startup check. |
| [predictions.py](../backend/routers/predictions.py) | Loads a PyTorch checkpoint and optional scaler at import, then handles single and batch scores and model info. |
| [agents.py](../backend/routers/agents.py) | Provides chat, company analysis, and news routes. |
| [agent_service.py](../backend/services/agent_service.py) | Runs news analysis, model interpretation, and synthesis in sequence. The model interpreter has a separate artifact path and falls back to its input label when the model or scaler is unavailable. |
| [news_service.py](../backend/services/news_service.py) and [groq_service.py](../backend/services/groq_service.py) | Handle provider calls, responses and fallbacks. Chat passes the latest six supplied history messages and optionally adds stored company fields. |

Company news starts from the stored company name and searches for English-language ESG coverage. The chat route calls Groq directly, without fetching news. The company-analysis route optionally retrieves articles, passes the stored ESG category into the interpretation stage, and returns the three stage results. The model interpretation stage uses score-based rules for its named factors where corresponding source fields exist.

## Persistence and runtime controls

- `esg_companies` stores one row per unique ticker. The company ranking excludes missing total scores. Sector counts and means use rows with both a sector and total score.
- `model_predictions`, `news_cache`, and `agent_analysis_cache` are defined by the schema. The active handlers do not write to these tables. Redis is the cache currently wired into analytics.
- Startup assumes PostgreSQL is already running with the target database. The startup handler does not call the legacy bootstrap helper. HTTP health checks database connectivity and reports cache availability. Schema presence, usable model features, and provider connectivity each need their own checks.
- The API has production trusted-host and CORS configuration, basic request-pattern filters, response security headers, and an explicit rate limit for health. The current routes are unauthenticated. Development CORS is broad, and synchronous database calls and model inference run inside async handlers. See the [deployment and validation notes](Data_and_Operations.md).
