# Local data

Place an authorized ESG ratings CSV at `data/raw/dataset.csv`. Create `data/raw/` if needed. The repository does not include the CSV, sample database records, or generated training data.

| Location | Purpose |
| --- | --- |
| `data/raw/dataset.csv` | Historical source snapshot. Notebooks read only the columns required for the audit or model. |
| `data/processed/risk_split.json` | Generated training, validation, and test membership plus the source fingerprint. |
| `data/raw/utilities-pilot/` | EPA source workbooks for the separate utilities pilot. |
| `data/processed/utility_peers.json` | Generated emissions data used by the Sectors page. |

Local data, checkpoints under `models/`, and executed notebooks and evaluation reports under `reports/` remain ignored. [Model workflow](../docs/model-design.md) · [Database import](../docs/data-and-operations.md#load-the-raw-snapshot) · [Utilities pilot](../docs/utility-pilot.md)
