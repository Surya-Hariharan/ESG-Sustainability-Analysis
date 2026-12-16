# ESG rating classifier

The model estimates a company’s recorded risk tier from five inputs in a historical ESG snapshot. The output describes that snapshot’s rating scheme. It carries no future-event outcome or independent validation against another data provider.

## Run the workflow

Place the authorized CSV at `data/raw/dataset.csv`, install `requirements.txt`, and run `python -m scripts.run_notebooks` from the root. The runner uses the Python environment that launched it. In Jupyter, open the same three notebooks in order using that environment’s kernel.

| Stage | What it does |
| --- | --- |
| [01 · Explore](../notebooks/01_explore_esg_data.ipynb) | Reports the source fingerprint, coverage, missing and invalid fields, and class and sector counts. The CSV is read without address or description columns. |
| [02 · Preprocess](../notebooks/02_preprocess_esg_data.ipynb) | Parses and validates the available features, preserves missing observations, maps source labels, and saves disjoint stratified ticker partitions to `data/processed/risk_split.json`. |
| [03 · Train and evaluate](../notebooks/03_train_esg_risk_model.ipynb) | Selects a logistic regression configuration on validation data, compares it with two baselines on the holdout, and verifies the export through the backend loader. |

## Data and evaluation choices

- **Inputs.** Environmental, social and governance risk scores, controversy score on the source’s 1–5 scale, and full-time employees. The provider’s total ESG risk score and percentile are excluded from the features. The component scores still carry much of the source rating information.
- **Labels.** Negligible and Low map to Low. Medium maps to Medium. High and Severe map to High. Companies missing a label or any valid model input are excluded from the modeling cohort. This avoids assigning labels to unrated companies and evaluates the same complete-input contract the API serves.
- **Split.** The fixed seed is 42, with roughly 60% training, 20% validation, and 20% test. Each ticker appears exactly once across the partitions. A source digest and feature/label contract prevent reusing a split with a different CSV. [scikit-learn leakage guidance](https://scikit-learn.org/1.1/common_pitfalls.html)
- **Selection.** Standardization is fitted on training rows within each candidate. Validation macro F1 selects regularization and class weighting. After selection, fit on training plus validation and evaluate the holdout. Compare the result to a majority-class predictor and a small tree using the sum of the three component scores.
- **Reporting.** Keep per-class precision, recall, F1, and support, confusion matrices, accuracy, balanced accuracy, and macro F1. Probability log loss is reported for the classifier. No separate calibration study has been performed.

## Verified run on the local snapshot

Of 503 companies, 400 had an observed label and all five model inputs. The split contained 240 training, 80 validation, and 80 held-out companies. The exported classifier achieved **96.25% accuracy and 0.960 macro F1** on that holdout. The majority baseline reached 0.207 macro F1, and the component-sum tree reached **0.990**. The classifier identified all 10 High examples and assigned one Medium example to High.

The stronger component-sum baseline is evidence that the source labels can be closely reconstructed from the supplied components. Recheck both methods on a separate dated snapshot before relying on either for screening.

## Serving and generated files

`models/risk_classifier.pt` packages the fitted logistic coefficients, feature order, class IDs, and scaling statistics in a PyTorch weights-only compatible format. Notebook 03 checks that the API loader returns the same labels and probabilities as scikit-learn over every holdout row before replacing the local checkpoint. Restart FastAPI after regenerating the file. [PyTorch serialization](https://docs.pytorch.org/docs/stable/notes/serialization) · [API reference](api-reference.md#predictions)

`reports/risk-evaluation.json` holds aggregate evaluation metrics, package versions, and the source fingerprint. `reports/notebooks/` holds executed copies. These outputs and the split manifest stay Git-ignored. Source notebooks keep empty output cells.
