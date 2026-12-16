# Local data

Place the ESG ratings CSV (the S&P 500 ESG risk snapshot) at `data/raw/dataset.csv`. The file is not committed because it is not ours to redistribute.

Expected columns: `Symbol, Name, Address, Sector, Industry, Full Time Employees, Description, Total ESG Risk score, Environment Risk Score, Governance Risk Score, Social Risk Score, Controversy Level, Controversy Score, ESG Risk Percentile, ESG Risk Level`.

`ml/data.py` cleans it: it renames columns to snake_case, parses `"3,157"` employee counts, coerces scores to numbers and fills the one missing sector with `Unknown`. Training writes its outputs to `models/`, which is also git-ignored.
