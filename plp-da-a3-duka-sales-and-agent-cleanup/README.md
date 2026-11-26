# Duka Sales Exploration and Agent Network Clean-Up

This repository contains two PLP Week 3 analytics engagements: (1) sales exploration for Duka Electronics and (2) audit, cleaning and summarisation of a mobile-money agent transaction extract.

## Repository contents

- `generate_data.py` — both synthetic data generators, preserving Duka seed 2026 and agent seed 44.
- `duka_sales_exploration.ipynb` — inspection, feature engineering, Tasks 3–7, business interpretation and spreadsheet reconciliation.
- `excel/duka_branch_summary.xlsx` — sales data, branch lookup, SUMIFS branch summary, XLOOKUP region enrichment and a branch-by-channel formula cross-tab.
- `outputs/premium_online_coast_capital.csv` — Premium online orders from Nairobi and Mombasa.
- `cleaning_pipeline.py` — reusable `clean_agent_data(txns, agents)` function returning cleaned data and a cleaning log.
- `agent_cleanup.ipynb` — data-quality audit, cleaning, merge validation, county and weekly summaries, and Data Quality Report.
- `outputs/agent_transactions_clean.csv` — cleaned transactions.

## Requirements and setup

Python 3.10 or later is recommended.

```bash
python -m pip install -r requirements.txt
```

## Regenerate the data

From the repository root:

```bash
python generate_data.py
```

This creates `duka_sales.csv` (1,000 orders), `agents.csv` (20 agents) and `agent_transactions.csv` (600 generated transactions plus 12 duplicate rows). Raw data is excluded from version control by `.gitignore`.

## Run the notebooks

```bash
jupyter notebook
```

Run `duka_sales_exploration.ipynb` and `agent_cleanup.ipynb` from top to bottom. Both expect raw generated CSVs in the repository root and write deliverables to `outputs/`. Restart the kernel and choose **Run All** before committing so all outputs are visible.

## Duka Electronics — Executive Summary

- Duka Electronics recorded 1,000 orders worth KES 71,792,500 across 5 branches from 01 Jan to 29 Jun 2026.
- Nairobi led branch revenue with KES 26,106,100 (36.4% of total), while Nairobi handled the most orders (376).
- Laptop was the top product by revenue at KES 41,535,000, whereas Tablet led units sold with 691 units.
- Weekday orders generated more revenue, KES 51,856,200 versus KES 19,936,300.
- April was the strongest month and June the weakest, a 24.0% difference; 83 Premium online orders came from Nairobi and Mombasa, worth KES 10,218,000.

## Agent network — before-and-after row counts

- Raw transaction rows: **612**
- Duplicate transaction rows removed: **12**
- Cleaned transaction rows: **600**
- Transactions with unknown agents after the left merge: **7**

Unknown-agent transactions are retained with missing county values so the transaction population is not silently reduced. Missing amounts are median-imputed and marked with `amount_imputed`; IQR outliers are flagged and retained for review.

## Spreadsheet note

The workbook includes a formula-driven PivotTable-style cross-tab using `SUMIFS`. `openpyxl` writes workbook formulas and tables but does not create a refreshable native Excel PivotTable cache. If a native PivotTable is mandatory, open the workbook in Excel and create it using **Insert → PivotTable**, with Branch in Rows, Channel in Columns and Sum of Revenue in Values. The notebook displays the matching pandas pivot.

## Data privacy

The datasets are synthetic. Never commit customer phone numbers or identifiable transaction records to a public repository. For real personal data, apply the Kenya Data Protection Act, 2019 through a lawful basis, transparency, purpose limitation, data minimisation, access controls, encryption, retention limits and appropriate de-identification.

## GitHub submission checklist

1. Create a **public** repository named exactly `plp-da-a3-duka-sales-and-agent-cleanup`.
2. Add all project files and folders.
3. Do not commit `duka_sales.csv`, `agents.csv` or `agent_transactions.csv`.
4. Restart and run both notebooks from top to bottom; ensure outputs are visible.
5. Push the repository and submit its URL on the PLP LMS.
