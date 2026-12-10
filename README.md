# Two Ledgers, One Population

CSE 163 final project by Charlie Cheng and Zhongtian Liu.

We study refugee arrivals to Washington State from FY2015 to FY2026. The data
are the State Department's Refugee Processing Center (RPC) reports (refugee
arrivals, SIV arrivals, arrivals by region and month) and the Census Bureau's
2024 five-year American Community Survey (ACS) language and place-of-birth
tables. The report is `report.pdf`; the Part 2 EDA is `eda.pdf`.

## 1. Setup

- **Python 3.10 or newer** (we tested on Python 3.13.5, Windows 11).
- Install the libraries from the repository root:

  ```bash
  pip install -r requirements.txt
  ```

  `requirements.txt` lists pandas, numpy, matplotlib, pdfplumber, PyMuPDF,
  opencv-python, rapidocr-onnxruntime (OCR), ruptures (change points), xlrd and
  openpyxl (Excel files), and flake8. The tested versions are pandas 3.0.6,
  numpy 2.2.6, matplotlib 3.10.8, pdfplumber 0.11.10, PyMuPDF 1.26.7,
  opencv-python 4.12.0.88, rapidocr-onnxruntime 1.2.3, ruptures 1.1.10,
  xlrd 2.0.2, openpyxl 3.1.5 and flake8 7.4.1.
- **No data download is needed.** Every published file is in `Dataset/`, and
  the OCR output and Census tables the pipeline needs are already saved in
  `data/`.

## 2. Reproduce every result

Run all commands from the **repository root** (the folder that contains this
README). Every path in the code is relative to it.

```bash
python src/main.py        # about 2 minutes: parse, baseline, analysis, figures
python test_project.py    # 34 tests; prints "all tests passed"
flake8 src test_project.py
```

`src/main.py` runs these steps in order:

1. `ocr.py`, only if a file in `data/ocr/` is missing (about 10 minutes).
2. `acs.py`, only if a Census table in `data/processed/` is missing.
3. `parse.py`, then `naive.py`, `analysis.py` and `figures.py`.

It writes the tidy data to `data/processed/`, every table in the report to
`outputs/` and every figure to `figures/`. All permutation tests use a fixed
seed (`SEED = 163` in `src/analysis.py`), so a re-run gives identical numbers.

**Optional full rebuild.**
- To re-run the OCR, delete `data/ocr/` before running `src/main.py`.
- To re-download the Census tables, delete `data/processed/acs_*.csv`. This
  also needs a free Census API key (https://api.census.gov/data/key_signup.html)
  saved as the only line of
  `Dataset/American_Community_Survey_5-year_Estimates(2024)/ACSKEY.txt`, and
  an internet connection. That file is git-ignored and not in the repository.

The reconciliation checks (below) fail loudly if a rebuild reads any number
differently.

## 3. Files

### Code (`src/`)

| File | What it does |
|---|---|
| `main.py` | Runs the whole pipeline (Section 2). This is the only file you need to run. |
| `ocr.py` | Recovers the three image-only tables with RapidOCR: FY2022 arrivals (scanned pages, read cell by cell), FY2024 arrivals (scrambled fonts, decoded by OCR voting) and the FY2024 region report (a picture). Writes `data/ocr/`. |
| `acs.py` | Downloads ACS tables B16001 (Washington), C16001 and B05006 (all 39 counties), with margins of error, from the Census Data API. Writes `data/processed/acs_*.csv`. |
| `parse.py` | Rebuilds every report (Excel, text PDF and OCR output) as one tidy table, standardizes nationality names, and runs the reconciliation checks: row sums, state totals, the Grand Total and the separate region report. |
| `naive.py` | Baseline: what pdfplumber's off-the-shelf `extract_table()` gets from each PDF, compared row by row with the verified parse. |
| `analysis.py` | Every table in the report: the RQ1 permutation tests under four settings, RQ2 change points and block-permutation tests, RQ3 language-visibility bounds and county estimates, and RQ4 two-ledger shares. |
| `figures.py` | Draws the eight figures from the tables in `outputs/`. |

### Tests

`test_project.py` holds 34 tests. Unit tests run each helper on small
hand-made inputs. Data tests compare the parsed tables with totals the
publisher prints and with values read by eye from the page images. Two
tests check results the report relies on: the RQ2 positive control and the
naive-parse baseline. Run it after `src/main.py`.

### Data

- `Dataset/`: the published files under the publisher's names.
  - `Refugee_Arrivals_by_State_and_Nationality/`: source A, FY2015–FY2026.
  - `SIV_Arrivals_by_Nationality_and_State/`: source B, FY2015–FY2025. No
    FY2026 file was published.
  - `Refugee_Arrivals_by_Region/`: source D.
  - `Census_Language_Code_List/`: the code list behind the language
    crosswalk.
  - The three `ACSDT1Y*.csv` files in the ACS folder are early downloads from
    data.census.gov. The code does not read them; it uses the API tables.
- `data/crosswalk.csv`: nationality → language → Census code → B16001 and
  C16001 category, with the source for each row.
- `data/ocr/`: raw OCR strings, before any checks.
- `data/processed/`: tidy tables (`arrivals.csv`, `region.csv`, `acs_*.csv`)
  plus the audit files `checks.csv` (reconciliation checks per report),
  `repairs.csv` (the one cell filled from its row sum) and
  `nationality_map.csv`.

### Results

| Research question | Tables (`outputs/`) | Figures (`figures/`) |
|---|---|---|
| Data quality | `naive_parse.csv`, `dataset_sizes.csv`, `month_coverage.csv` | `f7_reconciliation.png`, `f8_naive_parse.png` |
| RQ1 Who arrives? | `wa_annual.csv`, `wa_top5.csv`, `rq1_settings.csv`, `rq1_permutation.csv`, `rq1_turning_point.csv`, `rq1_noise.csv` | `f2_composition.png` |
| RQ2 When does it stop? | `national_monthly.csv`, `wa_monthly.csv`, `rq2_*_drops.csv`, `rq2_breaks.csv`, `rq2_segment_tests.csv`, `rq2_event_gaps_*.csv` | `f1_monthly.png` |
| RQ3 Who does the count miss? | `crosswalk_tiers.csv`, `rq3_visibility_*.csv`, `rq3_pooled.csv`, `rq3_main_languages.csv`, `rq3_acs_state.csv`, `rq3_counties.csv` | `f5_tiers.png`, `f6_counties.png` |
| RQ4 Two ledgers | `rq4_join_counts.csv`, `rq4_siv_share.csv`, `rq4_periods.csv`, `rq4_birth_counties.csv` | `f3_ledgers.png`, `f4_siv_share.png` |

## 4. Data notes

- The FY2015–FY2020 state reports print annual totals only. Washington's
  monthly series therefore starts in FY2021. The national monthly series
  (region report) covers all 144 months.
- Every report reconciles exactly with its printed totals. One exception is
  documented: the FY2018 region file, regenerated in 2020, counts 26 more
  arrivals than the FY2018 state file.
- Parolees and asylees appear in neither RPC report, so every share in RQ4 is
  a share of *recorded* arrivals.
