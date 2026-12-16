<div align="center">

<img src="docs/assets/banner.svg" alt="ESG Sustainability Analysis: estimate ESG risk for unrated companies from public profile data" width="100%"/>

<br/>

<img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11"/>
<img src="https://img.shields.io/badge/scikit--learn-1.9-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn 1.9"/>
<img src="https://img.shields.io/badge/FastAPI-0.168-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
<img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 18"/>
<img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript"/>
<img src="https://img.shields.io/badge/Tailwind-3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS"/>
<br/>
<img src="https://img.shields.io/badge/tests-24%20passing-2EA44F?style=flat-square" alt="24 tests passing"/>
<img src="https://img.shields.io/badge/CV%20MAE-3.63%20pts-7C6CF2?style=flat-square" alt="Cross-validated MAE 3.63"/>
<img src="https://img.shields.io/badge/vs%20sector%20average-%E2%88%9216%25%20error-7C6CF2?style=flat-square" alt="16% lower error than the sector average"/>
<img src="https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square" alt="MIT license"/>

**[The problem](#-the-problem)** · **[Results](#-results)** · **[Workflow](#-how-it-works)** · **[Dashboard](#-the-dashboard)** · **[Quick start](#-quick-start)** · **[API](#-api)** · **[Full write-up](docs/project.md)**

</div>

<br/>

## 🎯 The problem

Many companies have **no third-party ESG risk rating**. In this S&P 500 snapshot, **73 of 503** are unrated, yet anyone screening a portfolio still needs a first view of where they sit.

> [!IMPORTANT]
> **Question:** can a company's *Total ESG Risk score* (lower is better) be estimated from **public profile data alone** (sector, industry, employee count and business description)? And does that beat the naive answer of *"use the sector average"*?

> [!NOTE]
> The provider's total is exactly **E + S + G**, so a model given those scores would just learn a sum. Every provider output (E/S/G scores, percentile, risk level, controversy) is **excluded**, and a test fails if any of them reaches the model.

<br/>

## 📊 Results

Scored on companies the model **never saw during training**, using nested, grouped cross-validation:

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#7c6cf2"}}}}%%
xychart-beta
    title "Cross-validated mean absolute error (lower is better)"
    x-axis ["Global mean", "Sector mean", "Industry mean", "Ridge 🏆", "Grad. boosting"]
    y-axis "MAE (risk points)" 0 --> 6
    bar [5.61, 4.30, 3.81, 3.63, 4.20]
```

| | Model | MAE ↓ | RMSE ↓ | R² ↑ |
|:-:|---|:-:|:-:|:-:|
| ⚪ | Global mean *(baseline)* | 5.61 ± 0.39 | 6.88 | −0.01 |
| 🟡 | Sector mean *(baseline)* | 4.30 ± 0.29 | 5.50 | 0.35 |
| 🟠 | Industry mean, sector fallback *(baseline)* | 3.81 ± 0.32 | 4.94 | 0.47 |
| 🏆 | **Ridge regression** (TF-IDF + one-hot, α = 1) | **3.63 ± 0.26** | **4.74** | **0.52** |
| 🔵 | Histogram gradient boosting | 4.20 ± 0.32 | 5.41 | 0.37 |

<table>
<tr>
<td width="50%" valign="top">

**What the model learned**

- 🧭 **Sector** matters most (+1.95 MAE when shuffled).
- 🏭 **Industry** adds detail within a sector (+0.93).
- 📝 **Business description** adds a little (+0.25).
- 👥 **Employee count** adds nothing.

</td>
<td width="50%" valign="top">

**How far to trust it**

- 🎯 Tier accuracy **74%** · macro-F1 **0.67**
- 📏 80% range: **−5.2 / +5.8** points (80% coverage on held-out folds)
- ⚠️ Catches only **34%** of High-risk companies, because estimates are pulled toward the average

</td>
</tr>
</table>

<br/>

## 🔁 How it works

```mermaid
flowchart TB
    subgraph TRAIN ["🧠 Train · python -m ml.train"]
        direction LR
        A[("📄 dataset.csv<br/>503 companies")]:::data --> B["🧹 ml/data.py<br/>clean · parse · group"]:::ml
        B --> C["🧩 ml/features.py<br/>sector · industry<br/>log size · TF-IDF text"]:::ml
        C --> D{{"🔬 Nested grouped CV<br/>5 candidates"}}:::eval
        D -->|lowest MAE| E["🏆 Ridge pipeline<br/>refit on 430 rated"]:::ml
    end
    subgraph SERVE ["⚡ Serve · uvicorn + vite"]
        direction LR
        F[("💾 models/<br/>joblib · model card<br/>out-of-fold preds")]:::data --> G["⚡ FastAPI backend<br/>reuses ml/ feature code"]:::api
        G --> H["🖥️ React dashboard<br/>Insights · Companies<br/>Model · Estimator"]:::ui
    end
    TRAIN ==>|saves artifacts| SERVE

    classDef data fill:#1f6f4a,stroke:#7ee0b0,color:#ffffff
    classDef ml fill:#3b2f8f,stroke:#a59cff,color:#ffffff
    classDef eval fill:#8a5a12,stroke:#ffd27a,color:#ffffff
    classDef api fill:#0f5e57,stroke:#5fd6c8,color:#ffffff
    classDef ui fill:#8f2647,stroke:#ff8fa3,color:#ffffff
    style TRAIN fill:#7c6cf214,stroke:#7c6cf2
    style SERVE fill:#5fd6c814,stroke:#5fd6c8
```

<details>
<summary><b>🔬 How the evaluation avoids fooling itself</b> (click to expand)</summary>
<br/>

```mermaid
flowchart TB
    R["430 rated companies"] --> O["Outer loop<br/>3 × repeated 5-fold GroupKFold"]
    O --> T["Training folds"]
    O --> H["Held-out fold"]
    T --> I["Inner 3-fold GroupKFold<br/>tunes α / depth / learning rate"]
    I --> M["Fitted pipeline<br/>(TF-IDF & encoders fit here only)"]
    M -->|predict| H
    H --> S["MAE · RMSE · R²<br/>tier metrics · permutation importance"]

    style H fill:#8f2647,stroke:#ff8fa3,color:#ffffff
    style I fill:#8a5a12,stroke:#ffd27a,color:#ffffff
    style S fill:#1f6f4a,stroke:#7ee0b0,color:#ffffff
```

- **Grouped by company.** Share classes such as GOOG and GOOGL never land on both sides of a split.
- **No preprocessing leakage.** Every transform (TF-IDF, one-hot, imputation, scaling) is fitted inside the pipeline, on training folds only.
- **Honest tuning.** Hyperparameters are tuned on training folds only, so the reported error is never tuned on test data.
- **Out-of-fold estimates on the dashboard.** For rated companies the dashboard shows these estimates, so every gap you see is a real error.
- **Honest range check.** The 80% range is checked across folds: its bounds come from four folds' errors and its coverage is measured on the fifth.

</details>

<details>
<summary><b>⚡ What happens when you request an estimate</b></summary>
<br/>

```mermaid
sequenceDiagram
    autonumber
    actor U as You
    participant W as React estimator
    participant A as FastAPI
    participant M as Ridge pipeline
    U->>W: Sector, industry, employees, description
    W->>A: POST /api/predict
    A->>A: Validate input (Pydantic)
    A->>M: Same feature code as training
    M-->>A: Score
    A-->>W: score · 80% range · tier · sector average
    W-->>U: 35.8 High, 3.5 above the Energy average
```

</details>

<br/>

## 🖥️ The dashboard

<table>
<tr>
<td width="50%"><img src="docs/assets/insights.png" alt="Insights page: coverage tiles and risk by sector"/></td>
<td width="50%"><img src="docs/assets/model-card.png" alt="Model card page: baselines vs models, input importance, tier matrix, error by sector"/></td>
</tr>
<tr>
<td align="center"><b>📈 Insights</b>: sector risk, E/S/G mix, controversy and size</td>
<td align="center"><b>🧪 Model card</b>: baselines, importance, tiers, error by sector</td>
</tr>
</table>

| Page | What you get |
|---|---|
| 📈 **Insights** | Coverage, risk by sector, what drives each sector's score, how risk tracks controversy and size |
| 🏢 **Companies** | Search all 503 companies. See the provider score next to the model estimate, with the riskiest unrated companies first. |
| 🧪 **Model** | Baseline ladder, input importance, tier confusion matrix, error by sector, terms linked to risk, limitations |
| ✨ **Estimator** | Describe any company and get a score, an 80% range and a tier, compared with its sector average |

<br/>

## 🚀 Quick start

> [!TIP]
> You need **Python 3.11** and **Node.js 20+**. Commands are for PowerShell from the repository root.

**1 · Install** 🐍

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**2 · Add data and train** 🧠 (about 1 minute)

Put the ESG CSV at `data/raw/dataset.csv` ([format](data/README.md)), then:

```powershell
.\.venv\Scripts\python.exe -m ml.train
```

```text
Global mean                      MAE  5.61 +/- 0.39   RMSE  6.88   R2 -0.009
Sector mean                      MAE  4.30 +/- 0.29   RMSE  5.50   R2 +0.348
Industry mean (sector fallback)  MAE  3.81 +/- 0.32   RMSE  4.94   R2 +0.470
Ridge regression                 MAE  3.63 +/- 0.26   RMSE  4.74   R2 +0.516
Gradient boosting                MAE  4.20 +/- 0.32   RMSE  5.41   R2 +0.369

Selected: Ridge regression (MAE 3.63 vs sector mean 4.30, 15.7% lower)
```

**3 · Run** ⚡

```powershell
# Terminal 1: API on http://127.0.0.1:8000 (interactive docs at /api/docs)
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2: dashboard on http://127.0.0.1:8080
cd frontend; npm ci; npm run dev -- --host 127.0.0.1
```

<details>
<summary><b>🧪 Run the tests</b></summary>
<br/>

```powershell
.\.venv\Scripts\python.exe -m pytest      # 24 tests: cleaning, leakage guard, API contract, offline = online predictions
npm --prefix frontend run build           # type-check and production build
```

</details>

<details>
<summary><b>⚙️ Configuration</b></summary>
<br/>

| Setting | Where | Default |
|---|---|---|
| `CORS_ORIGINS` | `.env` (copy `.env.template`) | `http://127.0.0.1:8080,http://localhost:8080` |
| `VITE_API_URL` | `frontend/.env.local` | `http://127.0.0.1:8000` |

The dataset and trained model are git-ignored. A fresh clone needs the CSV and one `python -m ml.train` run before the API starts. Without a model, the API says so and exits.

</details>

<br/>

## 🔌 API

<details>
<summary><b>Endpoints</b> (FastAPI, Swagger at <code>/api/docs</code>)</summary>
<br/>

| Method | Endpoint | Returns |
|:-:|---|---|
| `GET` | `/health` | Status and the loaded model |
| `GET` | `/api/insights` | Coverage, sector stats, E/S/G mix, tier/controversy/size breakdowns |
| `GET` | `/api/companies?q=&sector=` | Every company: provider score, model estimate, error |
| `GET` | `/api/companies/{symbol}` | One company with components and its 80% range |
| `GET` | `/api/model` | The full model card |
| `POST` | `/api/predict` | Estimate for a new profile |

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/predict -Method Post -ContentType 'application/json' -Body '{
  "sector": "Energy", "industry": "Oil & Gas Integrated", "employees": 60000,
  "description": "Explores for, produces and refines crude oil and natural gas worldwide."
}'
```

```json
{ "score": 35.83, "low": 30.6, "high": 41.59, "tier": "High", "sector_average": 32.34 }
```

</details>

<br/>

## 🗂️ Project layout

```text
📦 ESG-Sustainability-Analysis
├── 🧠 ml/
│   ├── data.py         load + clean the CSV, tier thresholds
│   ├── features.py     model inputs, leakage exclusion list, preprocessing
│   ├── models.py       baselines + candidate models
│   └── train.py        nested grouped CV, selection, artifacts
├── ⚡ backend/
│   ├── main.py         FastAPI routes
│   ├── model.py        loads data + model once, answers queries
│   └── schemas.py      request / response models
├── 🖥️ frontend/src/
│   ├── pages/          Insights · Companies · Model · Estimator
│   └── components/     charts, shell, UI primitives
├── 🧪 tests/           data + API tests
└── 📚 docs/project.md  full method and results write-up
```

<br/>

## ⚠️ Limitations

> [!WARNING]
> - **One snapshot, one provider.** The model estimates where *this provider* would likely rate a company. It does not measure real-world ESG performance or forecast events.
> - **It under-calls High risk** (34% recall). Treat a Medium estimate near 30 as a possible High.
> - **Small sample (430 rated).** Some description terms linked to risk come from a single company, so read them as hints, not rules.

<br/>

<div align="center">

**[📚 Read the full write-up](docs/project.md)** · MIT licensed · Built by **[Surya Hariharan](https://github.com/Surya-Hariharan)**

<sub>Made with 🐍 scikit-learn · ⚡ FastAPI · ⚛️ React</sub>

</div>
