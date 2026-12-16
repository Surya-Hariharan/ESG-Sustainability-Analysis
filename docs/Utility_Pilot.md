# U.S. utility emissions pilot

The Sectors page compares attributed direct emissions for 25 U.S. utility companies across reporting years 2021–2023. This is a hand-selected group with EPA reporting coverage. It is separate from the legacy ESG ratings and does not require the historical ratings CSV.

## Build the data

With the project's backend dependencies installed, run this command from the repository root.

```powershell
.\.venv\Scripts\python.exe -m scripts.build_utility_pilot
```

The command downloads the two pinned EPA files if they are missing. If automated downloads are restricted, download the files from EPA and put them in `data/raw/utilities-pilot/`. Run with `--offline` to reuse those local copies. The resulting `data/processed/utility_peers.json` includes the source URLs and SHA-256 digests. Git ignores the downloaded workbooks and generated snapshot.

| Source | How the pilot uses it |
| --- | --- |
| EPA GHGRP 2023 Data Summary Spreadsheets | The annual `Direct Point Emitters` worksheets supply each covered facility's direct emissions in metric tons CO₂ equivalent. [EPA dataset page](https://www.epa.gov/ghgreporting/data-sets) |
| EPA GHGRP Reported Parent Companies | The worksheets for 2021, 2022, and 2023 supply parent names and ownership percentages by EPA facility ID and reporting year. [EPA ownership workbook](https://www.epa.gov/system/files/other-files/2024-10/ghgp_data_parent_company.xlsb) |
| SEC company identifiers | The SEC ticker directory supplies CIKs for the curated company list and the dashboard links to the issuer's EDGAR filings. The pilot does not extract financial or ESG facts from those filings. [SEC ticker directory](https://www.sec.gov/files/company_tickers.json) |

## Compare the results

Start the API and frontend using the [local setup instructions](../README.md#run-locally). Open **Sectors** and select a company and a reporting year under **Reported emissions for U.S. utilities**. The API is `GET /api/analytics/utilities/peers` with an optional `year` parameter. The default is the latest year in this local snapshot.

The builder joins direct emitters to ownership records by facility ID and reporting year. It matches EPA parent names to curated aliases via exact normalized names. It sums each facility's reported emissions multiplied by the reported ownership percentage. Repeated identical attribution rows count once, and conflicting shares stop the build. The displayed peer median uses other pilot companies with observations that year. Missing attribution remains unavailable and an explicitly reported zero remains zero.

Open the facility details to see the source IDs, ownership percentages and gross facility emissions. A company's attributed number covers only the included facilities and source worksheet. Changes in ownership, facility reporting, and corporate structure can affect year-to-year comparisons. Company size and generation mix also affect emissions totals, so this is a comparison of covered emissions rather than a measure of overall ESG risk or emissions efficiency.

The verified build matched facilities for all 25 companies in each reporting year, with 376 distinct facilities in 2021, 362 in 2022, and 358 in 2023. In 2023, Duke Energy's attributed total was 72.32 million metric tons CO₂e from 40 matched facilities. The median of its 24 reporting peers was 16.01 million metric tons CO₂e.
