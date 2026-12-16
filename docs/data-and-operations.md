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

The SQL demo seed is a separate set of 10 illustrative company rows with different values, including a controversy score above 50. The notebook's generated `data/processed/processed.csv` is a separate research artifact containing encoded, imputed and standardized values. Some of its columns have the same headings as the raw snapshot but no longer use the original scales.

## Load the raw snapshot

Create `data/raw/` if necessary and put your authorized source CSV at `data/raw/dataset.csv`. For a fresh clone without that file, use the 10-row SQL demo seed. [Local data layout](../data/README.md)

From the repository root, create a fresh database, for example `esg_snapshot`, and apply [01_create_tables.sql](../backend/sql/01_create_tables.sql) as in the [quick start](../README.md#2-create-and-seed-a-disposable-database). Skip the demo seed. The schema script drops the ESG tables if they already exist. The loader uses plain inserts, so running it twice against the same table fails on duplicate tickers and rolls back its insert transaction.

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
| `python -m scripts.report_generator` | Reads PostgreSQL and writes summary CSVs and a sector chart under `reports/`. This script also uses a controversy threshold of 50. |
| `scripts/data_preprocessor.py` | Exposes a reusable DataFrame preprocessor for offline workflows. Notebook 02 implements a separate preprocessing workflow. |
| `python -m scripts.model_trainer --input <file> --output <model.joblib>` | Trains the offline Random Forest. Use a deliberate output path to identify the experiment. |
| `scripts/model_predictor.py`, `scripts/model_validator.py` | Score or validate scikit-learn artifacts offline. Explicitly select the artifact and use the input schema expected by each script. |
| `scripts/hyperparameter_optimizer.py`, `scripts/experiment_tracker.py` | Optuna and MLflow experiment tooling. The optimizer imports the scikit-learn integration and the tracking module imports MLflow, which is optional in the requirements file. |
| `scripts/ai_agent_pipeline.py` | Separate CrewAI workflow for analyzing a company from CSV. Requires CrewAI dependencies and a Groq key, with optional Serper search. The dashboard uses the backend agents router instead. |

The notebooks are the source for the tracked PyTorch artifact. [Model design](model-design.md)

## Checks and troubleshooting

| Check or symptom | What to do or expect |
| --- | --- |
| Company routes return 503 | Start PostgreSQL and check the database name, credentials, and schema. Run the API from the repository root so it reads `.env`. |
| Health is green but analytics fail | Verify `esg_companies` exists and has the expected columns and records. Health only performs a connectivity query. |
| No controversies after full import | Use a cutoff of 4 to verify the historical snapshot's high-score rows. |
| Prediction status is incompatible | Export a weights-only checkpoint with the five API features, canonical class IDs, and embedded scaling statistics. [Model design](model-design.md) |
| Chat fails or news is empty | Check key configuration and the actual provider response. The status endpoint only checks the Groq configuration. |
| Frontend cannot load data | Check the browser's API URL, API reachability, and allowed origins and hosts when running in production mode. |

Run the Python suite with `.\.venv\Scripts\python.exe -m pytest -q`. The API and company research tests use local fixtures. The model contract checks require PyTorch. A frontend build uses `npm ci` followed by `npm run build` from `frontend/`. The build includes the application and Vite config type checks.

### Initial data and model review

- Built the frontend from a temporary checkout with Node 26 and npm 11. The install reported 18 dependency advisories. Their reachability in the application was not evaluated.
- Ran the Python suite with external providers disabled under Python 3.11. Two tests passed and one live-news test was skipped. The model-loading test can pass when the agent model is absent.
- Applied the SQL schema and demo seed in an isolated PostgreSQL 18 instance. Exercised the API with the FastAPI test client against that database. Health, listings, averages, detail, controversies, prediction calls, and provider-disabled chat and analysis responded. The test exposed the search 404 and the identical prediction outputs.
- Ran the documented raw import in a second database on the isolated instance. The five coverage counts matched the table query, the sector API returned 11 groups, and the controversy API returned 13 rows at a threshold of 4 and zero at its default of 50.
- Live provider responses, Redis-backed execution, browser workflows, and model retraining remain unverified by this review.

### Monolith and dashboard verification

- The Python suite covers request size and rate limits, CORS, company search, source attribution, peer calculation, and the prediction checkpoint contract. A production-mode smoke check also exercised trusted hosts, HTTPS response headers, and disabled documentation routes.
- Chrome exercised the dashboard against the local PostgreSQL snapshot, including search outside the initial ranking, company details, controversy filtering, utility peers, the risk demo, unavailable assistant feedback, and mobile layout.
- The frontend production build and type checks passed. The locked npm dependency audit returned zero known advisories at verification time. Live external providers and model retraining were outside this run.

### Deployment boundary

The repository supplies a Vite build and a FastAPI application. It has no checked-in container build or deployment manifest. For deployment planning, track schema migrations separately from the seed, provision a least-privilege database role, configure HTTPS and allowed origins, and add authentication or gateway controls and quotas where needed. Separate readiness for schema, model artifacts, and optional dependencies from the basic connectivity check. The maintenance SQL contains examples and a procedure that deletes old prediction records despite its archive name. Review retention and verify any maintenance job in an isolated environment before enabling it.
