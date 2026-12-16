# Project assessment

## Problem statement

Company ESG scores, controversy categories, employee counts, and sector classifications are difficult to compare consistently when their scales and coverage differ. An analyst needs to find a company, compare its measured risk with relevant peers, and identify controversy and news evidence worth reviewing. Missing ratings, a mismatch in scoring scales, and a generated interpretation can each change the conclusion if they appear as equivalent evidence.

The project's most defensible first outcome is a **reproducible, traceable ESG screening dashboard for the supplied company snapshot**. Use it to prioritize further investigation. The current data has no observation timeline or future outcome, so the project has no basis for measuring future-event prediction.

## Users and expected outcomes

The audiences and acceptance checks below are proposed project targets based on the available code and data.

| User workflow | Expected outcome | Acceptance evidence |
| --- | --- | --- |
| Find and compare a company | Locate any imported ticker, see the original risk values, and understand what is missing. | Search works beyond the first 100 companies. A company with no measured score remains discoverable and displays missing values. Detail values reconcile to the imported source row. |
| Compare sectors | See the average risk and measured company count for each sector in the snapshot. | The dashboard reconciles to a SQL query on the same snapshot. It shows coverage and score direction, and identifies small cohorts. |
| Review controversies | Find companies on the source's controversy scale and understand the selected cutoff. | A threshold of 4 returns the 13 raw records with numeric scores of 4 or 5. A missing or unavailable score does not become a zero. |
| Read company and news context | Know which statements come from stored ratings, recent articles, or generated interpretation. | Company facts carry dataset provenance. Article-based statements link to dated articles. Provider failure has a distinct state from an empty result. |
| Run an experimental classifier | Get a reproducible class with inputs, version and limits explained. | The UI and API agree on scale and class labels. Offline and endpoint outputs match for versioned fixtures. A baseline and held-out per-class performance are published. |
| Reproduce the project | Start from a fresh clone, load a known dataset, and check the key workflows. | Documented setup passes in a clean environment. One command or job verifies schema, import, API contract, and frontend build. |

## What the review found

- **Descriptive analytics is the strongest starting point.** PostgreSQL-backed rankings, sectors, and company detail returned results with the demo records. The raw dataset contains 503 distinct tickers across 11 named sectors. Seventy-three rows have no total ESG risk score or label.
- **The controversy screen is configured for the demo data.** Its cutoff of 50 returns the demo XOM row. The raw snapshot uses values 1–5, so its controversy page is empty by default. A raw `N/A` score also has a different meaning from zero.
- **Company search is incomplete.** The Companies page filters the first 100 results in memory. The dedicated API search path was intercepted by the ticker route and returned 404 in the local check.
- **Model performance and product behavior have diverged.** The browser uses a local formula. The PyTorch endpoint discarded all request inputs for the bundled 31-column checkpoint and mislabeled class probabilities. Two different requests returned identical results. The historical model metrics have methodological limits and cannot establish reliable inference. [Model design](Model_Design.md)
- **AI output needs provenance.** Chat includes optional company data and bounded history, while the separate analysis endpoint can combine news with the stored ESG label. It does not reliably distinguish stored labels from live predictions or empty news from provider failure.
- **Operations need a deployment baseline.** The setup uses destructive schema SQL for initial provisioning, an import-time database connection pool, incomplete readiness reporting, and generated model artifacts outside version control. No production rollout or throughput measurement was verified. [Data and operations](Data_and_Operations.md)

## Prioritized improvements

| Priority | Improvement | Completion check |
| --- | --- | --- |
| P0 | Make data trustworthy. Confirm the data source and permitted use, record the collection date and metric scales, and build a validated, repeatable import for the original measurements. Keep imputed and standardized research data separate. | A deterministic import reports accepted, rejected and missing records. A snapshot identifier and metric definitions are visible in each dashboard view. Existing data survives migrations and failed imports. |
| P0 | Fix the core exploration flow. Resolve search routing, use server-backed pagination and filters, handle nulls consistently, and use the correct controversy scale with a clear empty state. | Search reaches a ticker outside the initial listing. A sector mean and company count match SQL. The raw controversy results match the source file. |
| P0 | Label the browser calculator as a demo and gate the experimental API until the feature, class and artifact contracts are corrected. | The dashboard makes the scoring method and direction explicit. The API either serves a validated artifact or reports unavailability. |
| P1 | Choose a classifier use case and evaluate a simple baseline with observed labels and a split-safe pipeline. Compare the neural model only if it adds measurable value. | Publish held-out metrics by class, especially High. Record the intended precision/recall tradeoff, and verify identical features and class order in offline and API scoring. |
| P1 | Ground the assistant in dated records and citations. Separate stored facts, retrieved articles and generated interpretation. Add provider-offline cases. | Article claims link to their source. Tests cover no-key, timeout, no-results and stored-label fallback, with distinguishable output. |
| P1 | Add a reproducible development and release workflow. Version schema changes, pin dependencies and artifact digests, and add integration coverage and readiness checks. | A fresh environment tests known seed records and API contracts. Dependencies have a documented update and review process. Health and readiness give distinct signals. |
| P2 | Add longitudinal coverage and then evaluate trends or forecasting if the use case warrants it. | Multiple dated snapshots can be queried consistently. A future-target study uses a chronological holdout and a preselected baseline and success criterion. |

A practical first release review should find a company outside the ranking's first page, reconcile its measured values with the CSV, compare its sector using published coverage, and trace a controversy result back to the source scale.
