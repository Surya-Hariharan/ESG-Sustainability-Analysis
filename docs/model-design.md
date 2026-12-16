# Rating rule and modeling review

## Decision: the rating tier is a rule, not a model

Checked against the 430 companies with a rating in the snapshot:

- The provider's total score equals Environment + Social + Governance within 0.1 rounding.
- The provider's tier is a threshold on that total (Low up to 20, Medium up to 30, High above, with Negligible folded into Low and Severe into High).
- The rule reproduces the provider's tier for every company except those whose total sits within rounding distance of 20 or 30. The API flags those with `near_boundary`.

The earlier neural classifier was retired. Its earlier validation found the E+S+G sum was a stronger baseline, and it could not score the 73 unrated companies because they have no component scores. `backend/services/rating_rule.py` implements the rule and `tests/test_rating_rule.py` checks it against the snapshot.

## Preprocessing

`python -m scripts.import_ratings` validates the raw CSV and reports accepted, rejected, and missing records before anything reaches the database. See [data and operations](data-and-operations.md#load-the-raw-snapshot).

## Forward-looking modeling

The sections above cover rating reconstruction only. A forward-looking model needs an independent, dated outcome. Training is blocked until one has observed positive cases.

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
