# ESG Sustainability Analysis

This project brings a company ESG risk dataset into a web dashboard for exploratory screening. It ranks companies by reported risk, compares sector averages, and offers a separate news and chat workflow for qualitative context. The central question is **which companies or sectors deserve a closer look, and what evidence supports that decision?**

The dataset is a single company snapshot. The models classify existing ESG risk labels from snapshot features. A validated forecast of future ESG events would require dated observations and an independently defined future target. [Project assessment and expected outcomes](docs/project-assessment.md)

## What you can use today

| Feature | Current behavior |
| --- | --- |
| Companies and sectors | PostgreSQL-backed rankings, sector means, and company details. Search scans the loaded snapshot by ticker or name. |
| Utility emissions pilot | The Sectors page compares EPA-reported facility emissions for 25 U.S. utilities after the local snapshot is built. [Sources and build instructions](docs/utility-pilot.md) |
| Controversies | Choose a minimum recorded score. The dashboard starts at 4 on the historical snapshot's 1–5 scale. |
| Risk demo | A local calculator illustrates score direction. The experimental prediction API checks the saved checkpoint against the public feature contract before serving it. |
| Chat and company analysis | Chat uses optional Groq with recorded company context. Company analysis summarizes source ratings and available articles from NewsAPI. |

## Run locally

Use Python 3.11, Node.js 20 or newer with npm, and local PostgreSQL with its command-line clients on PATH. Run the following from the project root in PowerShell.

### 1. Prepare Python and local settings

```powershell
if (!(Test-Path .env)) { Copy-Item .env.template .env }
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install torch
```

Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` in the root `.env` to match your local database. Set `GROQ_API_KEY` for chat and `NEWS_API_KEY` for news. Use blank values for providers you are leaving disabled. Redis is optional. Install PyTorch to inspect or serve a compatible prediction checkpoint.

### 2. Create and seed a disposable database

These commands assume local PostgreSQL on port 5432 and a `postgres` role. Use a fresh database name and set `DB_NAME=esg_demo` in `.env` for this example. **Run `01_create_tables.sql` only on a disposable or newly created database. It drops existing ESG tables and dependent objects.**

```powershell
createdb -h 127.0.0.1 -U postgres esg_demo
psql -h 127.0.0.1 -U postgres -d esg_demo -v ON_ERROR_STOP=1 -f backend/sql/01_create_tables.sql
psql -h 127.0.0.1 -U postgres -d esg_demo -v ON_ERROR_STOP=1 -f backend/sql/02_bulk_data_import.sql
```

The second SQL file loads 10 demo records. To explore the 503-row snapshot instead, use the [raw dataset loading procedure](docs/data-and-operations.md#load-the-raw-snapshot) on a separate fresh database after applying the schema.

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
Invoke-RestMethod 'http://127.0.0.1:8000/api/predict/model/info'
```

## Documentation

| Document | Covers |
| --- | --- |
| [Project assessment](docs/project-assessment.md) | Problem statement, users, success criteria, observed gaps, and prioritized improvements |
| [Architecture](docs/architecture.md) | Application entry points, request and data flows, service boundaries, and persistence |
| [Data and operations](docs/data-and-operations.md) | Data dictionary, dataset coverage, full snapshot import, configuration, testing, and troubleshooting |
| [API reference](docs/api-reference.md) | Routes, inputs, rate limits, and response behavior |
| [Model design](docs/model-design.md) | Training notebooks, artifacts, checkpoint compatibility, and evaluation requirements |

The repository contains an [MIT license for the project code](LICENSE). The raw and processed datasets and local environment files are kept outside version control. Use the included demo SQL or supply your own authorized local data. [Local data layout](data/README.md)

Surya Hariharan is the project author and lead developer. [GitHub profile](https://github.com/Surya-Hariharan)
