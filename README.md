# ESG Sustainability Analysis

The website introduces the project and its sources on the landing page and provides a separate risk assessment page. The API also exposes company analytics, utility emissions comparisons, and research endpoints. [API reference](docs/api-reference.md)

The source dataset is a single company snapshot. A future-event forecast would require dated observations and a defined future outcome. [Training architecture review](docs/model-design.md)

## What you can use today

| Feature | Current behavior |
| --- | --- |
| Home | Explains the project, company snapshot, utility emissions pilot, and enforcement research. |
| Risk assessment | Rebuilds the provider's rating tier from the three component scores with a fixed rule (E+S+G, Low ≤ 20, Medium ≤ 30). It is not a learned model. |
| Appearance | The site follows the device theme on first visit. The light/dark switch remembers the visitor’s choice. |

## Run locally

Use Python 3.11, Node.js 20 or newer with npm, and local PostgreSQL with its command-line clients on PATH. Run the following from the project root in PowerShell.

### 1. Prepare Python and local settings

```powershell
if (!(Test-Path .env)) { Copy-Item .env.template .env }
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` in the root `.env` to match your local database. Set `GROQ_API_KEY` for chat and `NEWS_API_KEY` for news. Use blank values for providers you are leaving disabled. Redis is optional. The single `requirements.txt` includes the API, model, and notebook dependencies.

### 2. Create the database and load authorized data

These commands assume local PostgreSQL on port 5432 and a `postgres` role. Set `DB_NAME=esg_snapshot` in `.env` for this example. If the database already exists, skip `createdb`.

```powershell
createdb -h 127.0.0.1 -U postgres esg_snapshot
psql -h 127.0.0.1 -U postgres -d esg_snapshot -v ON_ERROR_STOP=1 -f backend/sql/01_create_tables.sql
```

Place the authorized source at `data/raw/dataset.csv` and run the [raw dataset loading procedure](docs/data-and-operations.md#load-the-raw-snapshot). The schema starts empty.

### 3. Start the API and dashboard

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Start the dashboard in a second terminal from the project root.

```powershell
Set-Location frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open the dashboard at [http://127.0.0.1:8080](http://127.0.0.1:8080). The API defaults to [http://127.0.0.1:8000](http://127.0.0.1:8000), with Swagger at [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs) in development. If the API runs elsewhere, copy `frontend/.env.template` to `frontend/.env.local`, set `VITE_API_URL` to the server origin, and restart Vite.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/health'
Invoke-RestMethod 'http://127.0.0.1:8000/api/analytics/companies/top?limit=3'
Invoke-RestMethod 'http://127.0.0.1:8000/api/rating/rule'
```

## Model research

The neural classifier has been retired: in the snapshot the provider's total score is exactly E+S+G and its tier is a threshold on that total, so the tier is a rule. The public-data pilot audits whether dated EPA enforcement outcomes can support a new model. [Training architecture review](docs/model-design.md)

## Documentation

| Document | Covers |
| --- | --- |
| [Project assessment](docs/project-assessment.md) | Problem statement, users, success criteria, observed gaps, and prioritized improvements |
| [Architecture](docs/architecture.md) | Application entry points, request and data flows, service boundaries, and persistence |
| [Data and operations](docs/data-and-operations.md) | Data dictionary, dataset coverage, full snapshot import, configuration, testing, and troubleshooting |
| [API reference](docs/api-reference.md) | Routes, inputs, rate limits, and response behavior |
| [Training architecture review](docs/model-design.md) | Findings from the retired workflow and requirements for the next design |

The repository contains an [MIT license for the project code](LICENSE). Raw datasets, generated model files, and credentials stay local. [Local data layout](data/README.md)

Surya Hariharan is the project author and lead developer. [GitHub profile](https://github.com/Surya-Hariharan)
