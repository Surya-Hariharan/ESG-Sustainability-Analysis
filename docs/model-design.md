# Preprocessing and training architecture review

The retired workflow could reproduce ratings for companies with complete inputs in the historical snapshot. In the local validation, all 73 companies without a recorded rating lacked required inputs. The workflow could therefore serve zero of the unrated companies in this dataset. The next design needs to decide whether to reconstruct a provider rating, estimate risk using independent observations, or forecast a dated event.

## What passed validation

- Preprocessing checked ticker uniqueness, feature ranges, and observed labels before splitting. It did not assign labels to unrated companies. The provider's total score and percentile were left out of the model inputs.
- Regenerating the stratified split produced the same 240 training, 80 validation, and 80 holdout tickers, with no overlap. Candidate scalers were fit on training rows. Macro F1 on the validation split selected the configuration before final fitting on the development rows.
- The saved checkpoint loaded through the application's inference code. Its predictions reproduced the recorded holdout macro F1. This verifies the serving path for that run.

## What needs to change

| Finding | Requirement for the new design |
| --- | --- |
| Complete-case filtering left 400 of 503 companies eligible. The API's required inputs are unavailable for the unrated group. | Measure feature coverage on the intended scoring population before choosing an input contract. Use independent, reliably available measurements and define when the model should abstain. |
| The sum of the provider's E, S, and G components was a stronger baseline than the exported classifier. The features may largely reconstruct the same provider's rating rules. | For rating reconstruction, compare with the simplest component-based rule. For forward-looking screening, define an independently observed, dated outcome and use only information available before the prediction date. |
| A random holdout from one snapshot provides an internal check. It contained just 10 High examples, and there was no probability calibration study. | Use a separate dated evaluation cohort and report per-class support, precision and recall, uncertainty, and calibration. For longitudinal data, split chronologically and explicitly handle recurring companies and parent groups. |
| Notebook preprocessing and API validation maintained separate feature ranges, and the loader looked for logistic-regression-specific metadata. | Version the feature schema and checkpoint format. Use the same validation and transformations in training and serving, and verify both labels and probabilities before publishing. |

The API still supports the existing checkpoint contract at `models/risk_classifier.pt`. Prediction requests return HTTP 503 until a compatible checkpoint is installed. Restart the API after installing one so the process reloads it. [API reference](api-reference.md#predictions)

## Independent outcome feasibility check

The first environmental screening candidate is whether a formal federal EPA settlement was entered during calendar year 2025 in a case linked to at least one facility in a utility’s frozen 2023 reporting footprint. This narrow outcome is independent of the historical ESG rating. It uses a case-level facility link, so a match would not establish that the company itself was a defendant or that a specific facility was named in the settlement. The source is a later ECHO extract, and EPA notes that case entry can lag. [EPA case data dictionary](https://echo.epa.gov/tools/data-downloads/icis-fec-download-summary)

The audit uses the EPA October 2024 GHGRP release and takes October 31 as its conservative availability cutoff. It joins by Facility Registry ID and deduplicates linked cases by activity ID. Earlier worksheets in the same release cannot serve as documented point-in-time features for earlier outcomes. [GHGRP datasets](https://www.epa.gov/ghgreporting/data-sets)

| Check | Result |
| --- | --- |
| Utilities with reported emissions | 25 of 25 |
| Facilities with an unambiguous registry ID | 352 of 358 |
| Utilities with a linked entered settlement in 2025 | 0 |
| Fully matched utilities with no linked settlement in the extract | 19 |
| Utilities with an incomplete facility join and no observed settlement | 6, kept unknown |

Training is blocked by the absence of observed positive cases and a second outcome period with verified feature availability. A next training run needs a broader dated cohort, point-in-time release records, and enough observed events to evaluate performance on a later period. No checkpoint is produced by this audit.

After building the [utilities snapshot](utility-pilot.md#build-the-data), run `python -m scripts.audit_enforcement_cohort` from the repository root. It downloads the ECHO archive if missing and writes the coverage audit and source fingerprints under ignored `data/processed/enforcement_cohort_audit.json`.
