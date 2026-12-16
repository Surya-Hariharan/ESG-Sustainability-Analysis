# Data and operations

## Source and coverage

The historical snapshot contains 503 distinct tickers and 15 columns, with 11 named sectors. Of the 503 companies, 430 have a total ESG risk score and source risk label. Raw labels are Low (187), Medium (184), High (50), Negligible (6), and Severe (3), with 73 missing. Numeric controversy scores exist for 403 rows, another 27 contain `N/A`, and 73 are blank. The originally reviewed CSV matched the published Kaggle dataset by parsed rows. Keep the CSV local. The original data collection date and upstream redistribution terms are still unverified. [Kaggle dataset](https://www.kaggle.com/datasets/pritish509/s-and-p-500-esg-risk-ratings)

| Raw field | PostgreSQL field | Interpretation and handling |
| --- | --- | --- |
| Symbol, Name | `symbol`, `name` | Ticker is the unique record key. Both fields are required. |
| Address, Description | `address`, `description` | Company reference text. |
| Sector, Industry | `sector`, `industry` | Sector means use companies with a named sector and measured total score. |
| Full Time Employees | `full_time_employees` | Non-negative employee count. Remove thousands separators during import. Missing counts stay null. |
| Total ESG Risk score | `total_esg_risk_score` | Lower scores rank first. The observed raw range is 7.1–41.7. |
| Environment Risk Score, Social Risk Score, Governance Risk Score | `environment_risk_score`, `social_risk_score`, `governance_risk_score` | Reported risk component values. Preserve the raw scale in analytics. |
| Controversy Level, Controversy Score | `controversy_level`, `controversy_score` | Source category text and numeric severity. The raw numeric scale is 1–5. Keep missing and `N/A` scores nullable. |
| ESG Risk Percentile | `esg_risk_percentile` | Source strings include values such as `23rd percentile`. Extract the ordinal number for the database. |
| ESG Risk Level | `esg_risk_level` | Source category with five observed labels. Preserve the original label and nulls in analytics. |

Database analytics uses the original measurements after field normalization. Notebook preprocessing builds a split manifest. The fitted scaling statistics are embedded in the checkpoint.

## Load the raw snapshot

Create `data/raw/` if necessary and put your authorized source CSV at `data/raw/dataset.csv`. Company analytics remains empty until source data is imported. [Local data layout](../data/README.md)

From the repository root, create a database such as `esg_snapshot` and apply [01_create_tables.sql](../backend/sql/01_create_tables.sql) as in the [quick start](../README.md#2-create-the-database-and-load-authorized-data). The schema can be reapplied to existing tables. The loader uses plain inserts, so running it twice against the same snapshot fails on duplicate tickers and rolls back its insert transaction.

Set `DB_NAME=esg_snapshot` in the root `.env` and ensure the remaining database settings match the fresh database. The following PowerShell example loads that file into the shell's Python process and normalizes the raw CSV before passing it to the existing loader. Exported database environment variables take precedence over `.env`.

```powershell
@'
import os

import pandas as pd
from dotenv import load_dotenv

from backend.database_utils import load_dataframe_to_db

load_dotenv(".env")
if os.environ.get("DB_NAME") != "esg_snapshot":
    raise SystemExit("Set DB_NAME to the fresh esg_snapshot database before importing.")

data = pd.read_csv("data/raw/dataset.csv", dtype="string")
data.columns = data.columns.str.strip().str.lower().str.replace(" ", "_", regex=False)
data["full_time_employees"] = pd.to_numeric(
    data["full_time_employees"].str.replace(",", "", regex=False), errors="raise"
).astype("Int64")
data["esg_risk_percentile"] = pd.to_numeric(
    data["esg_risk_percentile"].str.extract(r"^\s*(\d+)", expand=False),
    errors="raise",
)
for column in (
    "total_esg_risk_score",
    "environment_risk_score",
    "social_risk_score",
    "governance_risk_score",
    "controversy_score",
):
    data[column] = pd.to_numeric(data[column], errors="raise")

print(f"Inserted {load_dataframe_to_db(data, 'esg_companies')} rows.")
'@ | .\.venv\Scripts\python.exe -
```

The historical snapshot should insert 503 companies. Verify coverage in the database.

```sql
SELECT COUNT(*) AS companies,
       COUNT(DISTINCT sector) AS named_sectors,
       COUNT(total_esg_risk_score) AS scored_companies,
       COUNT(controversy_score) AS controversy_scores,
       COUNT(*) FILTER (WHERE controversy_score >= 4) AS controversy_4_or_more
FROM esg_companies;
```

Expected counts are `503`, `11`, `430`, `403`, and `13`. The Controversies page starts at 4 and lets you change the cutoff. The same comparison is available at `/api/analytics/companies/high-controversy?min_score=4`.

## Configuration

| Setting | Where it is read | Effect |
| --- | --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | API settings read root `.env`. Bulk helpers read the process environment. | PostgreSQL connection. `scripts/database_loader.py` expects already normalized headers and accepts `--csv` and `--table`. |
| `ENVIRONMENT`, `CORS_ORIGINS_STR`, `ALLOWED_HOSTS_STR` | Root `.env` or environment variables. | Supply the browser origin in `CORS_ORIGINS_STR`. Production additionally checks allowed hosts and disables interactive docs and OpenAPI. |
| `GROQ_API_KEY`, `NEWS_API_KEY` | Root `.env` or environment variables. | Enable the respective providers. Groq is configured in code with `llama-3.3-70b-versatile`. Live model availability depends on the provider. |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB` | Root `.env` or environment variables. | Enables analytics caching when the instance is reachable at service initialization. Defaults are localhost, 6379, and database 0. |
| `LOG_LEVEL` | Root `.env` or environment variables. | Configures application logging. Uvicorn flags set host, port, workers, and reload. |
| `VITE_API_URL` | Frontend environment, such as `frontend/.env.local`. | Browser-visible server origin. Set it before starting or building Vite. Keep provider credentials in the backend. |

Copy the [backend template](../.env.template) to `.env` and use the [frontend template](../frontend/.env.template) for a custom browser API URL. Configure the database schema and data before using company analytics. Per-route limits are documented in the [API reference](api-reference.md).

## Offline utilities

These utilities are separate from dashboard startup. Run database utilities from the root in module form with PostgreSQL environment variables set. Their argument help is available where the script defines a CLI.

| Utility | Purpose and requirements |
| --- | --- |
| `python -m scripts.database_loader --csv <file>` | Inserts a CSV whose headers and values already match the database schema. The raw-snapshot procedure above applies the necessary conversion. |
| `python -m scripts.report_generator` | Reads PostgreSQL and writes summary CSVs and a sector chart under `reports/`. This script uses a controversy threshold of 4 on the historical scale. |
| `python -m scripts.run_notebooks` | Runs exploration, split preparation, and model training in fresh kernels using the packages in `requirements.txt`. |

## Checks and troubleshooting

| Check or symptom | What to do or expect |
| --- | --- |
| Company routes return 503 | Start PostgreSQL and check the database name, credentials, and schema. Run the API from the repository root so it reads `.env`. |
| Health is green but analytics fail | Verify `esg_companies` exists and has the expected columns and records. Health only performs a connectivity query. |
| No controversies after full import | Use a cutoff of 4 to verify the historical snapshot's high-score rows. |
| Prediction status is incompatible | Export a weights-only checkpoint with the five API features, canonical class IDs, and embedded scaling statistics. [Model design](model-design.md) |
| Chat fails or news is empty | Check key configuration and the actual provider response. The status endpoint only checks the Groq configuration. |
| Frontend cannot load data | Check the browser's API URL, API reachability, and allowed origins and hosts when running in production mode. |

Run `python -m scripts.run_notebooks` to execute the notebook workflow and check the exported model against the serving loader. Inspect `reports/risk-evaluation.json` for cohort coverage, holdout metrics and environment versions. Run `npm ci` and `npm run build` from `frontend/` for TypeScript checks and a production build.

### Deployment boundary

The repository supplies a Vite build and a FastAPI application. It has no checked-in container build or deployment manifest. For deployment planning, track schema migrations separately from the seed, provision a least-privilege database role, configure HTTPS and allowed origins, and add authentication or gateway controls and quotas where needed. Separate readiness for schema, model artifacts, and optional dependencies from the basic connectivity check. The maintenance SQL contains examples and a procedure that deletes old prediction records despite its archive name. Review retention and verify any maintenance job in an isolated environment before enabling it.
