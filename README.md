# ESG Risk Estimator

This project estimates a company's **Total ESG Risk score** from public profile data alone: sector, industry, employee count and business description. A trained model fills the gaps for companies that have no third-party ESG rating. A dashboard shows the data insights, the model's honest error and a live estimator.

On the S&P 500 snapshot (503 companies, 73 unrated), the selected Ridge model's cross-validated MAE is **3.63 points**. That is **16% lower** than predicting the sector average (4.30), with R² 0.52 against 0.35. Full method and results: [docs/project.md](docs/project.md).

```
data/raw/dataset.csv ─► ml/train.py ─► models/ (model + model card + out-of-fold predictions)
                          ▲ ml/data.py, ml/features.py (shared with the API)
                          ▼
              backend/ (FastAPI) ─► frontend/ (React: Insights · Companies · Model · Estimator)
```

## Run locally

Requirements: Python 3.11 and Node.js 20+. Run from the repository root in PowerShell.

```powershell
# 1. Python environment
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Data: put the CSV at data/raw/dataset.csv (see data/README.md), then train (~1 minute)
.\.venv\Scripts\python.exe -m ml.train

# 3. API on http://127.0.0.1:8000 (docs at /api/docs)
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, start the dashboard on http://127.0.0.1:8080:

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

To point the dashboard at another API, set `VITE_API_URL` in `frontend/.env.local`. To allow other browser origins, set `CORS_ORIGINS` (see `.env.template`).

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest        # data cleaning, leakage guard, API contract, offline = online predictions
npm --prefix frontend run build             # type-check and production build
```

## Project layout

| Path | Purpose |
| --- | --- |
| `ml/data.py` | Load and clean the CSV; risk-tier thresholds |
| `ml/features.py` | Model inputs, leakage exclusion list, preprocessing pipeline |
| `ml/models.py` | Baselines and candidate models |
| `ml/train.py` | Nested grouped cross-validation, model selection, artifacts |
| `backend/` | FastAPI app that serves insights, companies, the model card and predictions |
| `frontend/` | React + Tailwind dashboard |
| `tests/` | pytest suite |

MIT licensed. Author: [Surya Hariharan](https://github.com/Surya-Hariharan).
