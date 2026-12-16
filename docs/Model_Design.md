# ESG risk model design

The active prediction API uses a PyTorch multilayer perceptron to classify the ESG risk category already associated with a company snapshot. The browser predictor is a separate local calculator. The Random Forest pipeline under `scripts/` is an offline alternative and is unused by the active prediction routes.

## Research workflow

| Stage | Implementation and outputs |
| --- | --- |
| 1. Explore | [Notebook 01](../notebooks/01_ESG_Data_Exploration_Analysis.ipynb) profiles missingness, distributions, sectors, and relationships in the raw CSV. |
| 2. Preprocess | [Notebook 02](../notebooks/02_Data_Preprocessing_Pipeline.ipynb) performs cleaning, imputation, outlier analysis, feature engineering, categorical encoding, correlation pruning, and scaling. It writes `data/processed/processed.csv` plus processing metadata. |
| 3. Train and evaluate | [Notebook 03](../notebooks/03_ESG_Risk_Model_Training.ipynb) builds numeric features, maps five source labels to three classes, makes stratified splits, tunes and retrains a neural network, and saves the model, scaler, metrics, and plots. |

Launch notebooks with their working directory set to `notebooks/` so relative paths resolve. Use a scratch copy if regenerating outputs for comparison. The notebooks reuse the tracked artifact paths. The recorded historical versions are incomplete. In particular the local scaler reports that it was fitted under scikit-learn 1.2.2, and notebook 02 uses pandas calls whose behavior changes across major versions. The notebook workflow has no locked environment or clean-run automation.

## Features, labels, and artifacts

The checkpoint expects 31 ordered inputs. They include the total ESG score, its component scores, controversy score, employee count and its log transform, missingness and imputation indicators, outlier metrics, a data-confidence feature, category codes, and one-hot indicators. The hidden layers use 512, 256, and 128 units with batch normalization, ReLU, and dropout. Three logits represent classes by numeric ID.

| ID | Canonical class | Source labels |
| --- | --- | --- |
| 0 | Low | Low, Negligible |
| 1 | Medium | Medium |
| 2 | High | High, Severe |

- [esg_risk_model.pt](../models/esg_risk_model.pt) is tracked. Notebook 03 saves the weights, architecture, feature order, label mapping and scaler statistics in the checkpoint.
- `models/scaler.pkl` is generated and Git-ignored. Runtime prediction looks for this separate file and skips scaling if it is missing. It does not use the embedded scaler statistics.
- [model_metadata.json](../models/model_metadata.json) records training characteristics and historical evaluation results. The active API takes most published model-info fields from the checkpoint, while the separate JSON is read for logging.
- The offline [Random Forest trainer](../scripts/model_trainer.py) saves a scikit-learn pipeline from five snake_case inputs using [backend/model.py](../backend/model.py). Generating a joblib file does not replace the API checkpoint.

## Recorded results and what they measure

The checked-in January 29, 2026 run reports **86.84% accuracy and 86.69% weighted F1** on 76 held-out rows. The original split assigned 351 training, 76 validation and 76 test records. Notebook 03 combines training and validation for its final fit. The threshold experiment in metadata records **75% recall and 37.5% precision** for High at a 0.10 threshold. The API uses argmax. The stored threshold field name refers to 80% recall, above the recorded result.

These are historical measurements of a classification experiment. Notebook 02 learns preprocessing statistics on the full dataset before notebook 03 splits it. It also fills missing target labels, increasing the number of Low labels in the available processed data by 73. The same-snapshot total score is a model input and may encode much of the source label. Final retraining refits the scaler on combined training and validation data while test tensors were prepared with the earlier scaler. Together these limit the interpretation and reproducibility of the reported performance.

## Current serving defects

1. The request creates five snake_case keys. The 31 columns stored in the checkpoint use different names. The API fills unmatched features with zero, which in this artifact discards all five supplied values. Two very different valid requests returned identical probabilities in the local check.
2. The API indexes the five source-label keys using a three-class output index. The returned probability keys were `Low`, `Negligible`, and `Medium`; there was no `High` key. The model-info endpoint still advertised all five keys.
3. A checkout can load the checkpoint without its ignored scaler and report `loaded`. The local scaler also produces a version warning with a newer scikit-learn environment.
4. The company-analysis interpreter resolves the model one directory above the normal working directory. Its separate preprocessing and label logic can diverge from the prediction API. When it cannot load the required artifacts, it uses the company record's existing category.
5. The frontend never sends inputs to the PyTorch endpoint. Its sliders imply higher scores mean better ESG performance, while the dataset's total risk score is sorted lower-first.

## Validation required for a usable classifier

Pick the intended use first. For **classifying an existing rating**, compare against a same-snapshot ESG-score rule and report the contribution of other features. For **screening companies without a known rating**, exclude features that would be unavailable or reveal the label at scoring time. For **forecasting**, obtain dated observations, define a future target and prediction horizon, and split chronologically.

For any chosen scope, train with observed labels, split before fitting preprocessing, keep the final test untouched during threshold selection, and report per-class precision and recall, macro F1, calibration, and the confusion matrix alongside weighted results. Publish one versioned feature and class contract together with the fitted transforms. Use training/serving parity checks, missing-artifact readiness checks, and known-input regression cases before wiring the browser or assistant to the model.
