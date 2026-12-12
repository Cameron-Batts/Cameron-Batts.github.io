# Emergency Department Wait Times Across U.S. Hospitals (SQL)

SQL analysis of CMS Hospital Care Compare data on emergency department (ED) throughput for 4,081 U.S. hospitals.

**Live write-up:** https://cameron-batts.github.io/healthcare_ed_throughput.html

## Key findings

| Finding | Result |
|---|---|
| National median time in the ED (discharged patients) | 148 min |
| Very high vs. low volume EDs | 192.5 vs. 120 min |
| Patients leaving before being seen, slowest vs. fastest quarter of hospitals | 2.95% vs. 0.70% |
| Mental health vs. all discharged patients (same hospitals) | 247 vs. 157 min |
| Longest and shortest state medians (10+ hospitals) | MD 241 min, ND 105 min |
| ED time by CMS star rating | 162 to 172 min, little difference |

## Files

| Path | What it does |
|---|---|
| `sql/01_clean.sql` | Types the raw text tables, turns CMS suppression text into NULL, pivots ED measures to one row per hospital |
| `sql/02_analysis.sql` | Six named analysis queries (CTEs, conditional aggregation, `ROW_NUMBER`, `NTILE`, `RANK`, window medians) |
| `run_analysis.py` | Loads the CSVs into SQLite, runs both SQL files, saves each result to `results/` |
| `build_page.py` | Builds the portfolio page and preview chart from `results/` |
| `data/` | CMS extracts used (columns trimmed; ED rows only for the timeliness file) |
| `results/` | Query output as CSV |

## Run it

```bash
python run_analysis.py   # Python 3.9+, standard library only
python build_page.py
```

## Data

CMS Hospital Care Compare, Provider Data Catalog, hospitals data released August 2026
(https://data.cms.gov/provider-data/topics/hospitals):

- `Hospital_General_Information.csv`: hospital type, ownership, state, overall star rating
- `Timely_and_Effective_Care-Hospital.csv`: ED measures EDV (volume, CY2024), OP-18b/c/d (median ED time, Oct 2024 to Sep 2025), OP-22 (left before being seen, CY2024)

These are hospital-level aggregates, so the analysis describes patterns across hospitals, not causes.
