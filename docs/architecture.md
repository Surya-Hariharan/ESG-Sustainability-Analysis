# Application architecture

One FastAPI process serves the company analytics, utility pilot, research assistant, and prediction endpoints. React renders the dashboard and calls that process. PostgreSQL holds company observations. Redis is an optional cache. The utilities snapshot is a local generated file. [API reference](api-reference.md)

```mermaid
flowchart LR
    UI["React dashboard"] --> API["FastAPI monolith"]
    API -->|"Company snapshot"| DB[("PostgreSQL")]
    API -->|"Optional analytics cache"| Redis[("Redis")]
    API -->|"Utilities pilot"| Snapshot["Local EPA snapshot"]
    API -->|"Research assistant"| Providers["Groq and NewsAPI"]
    API -->|"Experimental predictions"| Weights["PyTorch checkpoint"]
```

## Backend

| Location | Responsibilities |
| --- | --- |
| [main.py](../backend/main.py) | App entry point, API router registration, lifespan, and connectivity health. |
| [settings.py](../backend/settings.py) and [security.py](../backend/security.py) | Shared environment settings, response headers, payload limits, and per-route request limits. |
| [api](../backend/api) | Routes and request/response models grouped by company analytics, utility comparisons, assistant, and risk predictions. |
| [services](../backend/services) | Database queries, optional analytics cache, source snapshot comparison, external provider clients, and model loading. |
| [sql](../backend/sql) | Database provisioning, seed, and offline SQL queries. |
| [scripts](../scripts) | Database and EPA source ingestion for the dashboard. |

The database pool opens on first use. Connection or schema failures return an HTTP 503 for company queries, while static API documentation and the local utilities endpoint remain available. PostgreSQL values use bound parameters. The ranking, detail, sector, and controversy API queries can cache results for 600 seconds.

Development and production use the configured CORS origins. Production adds trusted-host checks and disables the interactive documentation and OpenAPI endpoints. Requests have a 256 KiB body limit. Chat, news, analysis, prediction, and health routes have process-local IP limits. Configure HTTPS at the ingress and shared quotas there if deploying multiple workers. The analytics and assistant endpoints are public within the deployment's access controls. [FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/) · [Starlette middleware](https://www.starlette.io/middleware/)

## Frontend

The public site has two pages. Home introduces the research and its data sources, including utility emissions. Risk Assessment checks model availability and offers predictions when a compatible checkpoint is installed. The theme follows the visitor’s system preference on first visit and remembers later changes in the browser. Company analytics, utility comparisons, and research remain available through the [API](api-reference.md).

React Query manages API calls and loading, error, and empty states. A shared page shell provides navigation, a single main region, and source information. The API client uses the browser's Fetch API. When hosting the Vite build, configure the host to serve `index.html` for browser routes. Compile `VITE_API_URL` with the correct API origin.
