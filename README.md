# Data Cleaning & Reporting Automation System

A modular Streamlit application for inspecting, cleaning, validating, visualizing, and reporting on CSV and Excel datasets. Cleaning is configurable, previewable, and applied to a copy; the original uploaded dataset is never overwritten.

## Features

- CSV, XLSX, and XLS upload with a data preview, inferred types, row/column counts, and column-level quality profile.
- Configurable whitespace trimming and text-case normalization, duplicate removal, numeric/date conversion, and selected-column missing-value handling.
- Preview cleaning changes and before/after metrics before explicitly applying them.
- Explainable data quality score: **80% completeness + 20% row uniqueness**. Completeness is non-missing cells / all cells; row uniqueness is non-duplicate records / all records. Empty datasets score 0.
- Interactive Plotly charts for missing values, duplicates, numerical distributions, categories, numeric correlations, and before/after comparison.
- Download cleaned CSV, cleaned Excel, a PDF report, and a column quality summary CSV.
- Included sample dataset with missing, duplicate, inconsistent, and invalid values.

## Project structure

```text
app.py
src/
  data_loader.py
  data_cleaner.py
  data_validator.py
  data_analyzer.py
  report_generator.py
  visualizer.py
assets/style.css
sample_data/messy_sales.csv
outputs/
tests/
requirements.txt
```

## Installation

Python 3.10 or later is recommended.

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS/Linux
source .venv/bin/activate
```

Install dependencies and run the focused test suite:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## Run the application

```bash
streamlit run app.py
```

Use the sidebar to move between the dashboard, upload/profile, cleaning studio, quality charts, and reports/downloads. In the cleaning studio, configure operations, select **Preview cleaning**, inspect the output, and only then choose **Apply this cleaning**. Reports and downloads are generated in memory for the active session.

## Cleaning behavior

- Trimming and text normalization only affect string cells in a working copy.
- Numeric/date conversion is applied only to columns selected by the user. Values that cannot be parsed become missing values, with counts noted in the operation log.
- Duplicate removal keeps the first matching row and is enabled by default.
- Missing-value handling is opt-in. Filling uses the configured numeric/text value; datetime columns use their mode when available. Row removal applies only to selected columns.
- The uploaded source stays available for comparison even after applying transformations.

## Validation and tests

Tests cover non-destructive cleaning, invalid numeric/date conversion, duplicate removal, selected missing-value handling, validation metrics, CSV loading, and PDF/quality-summary export. For manual end-to-end testing, load `sample_data/messy_sales.csv` in the app, preview the default cleaning, apply it, then download each report format.
