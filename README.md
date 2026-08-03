# FAERS Case Screening (Mounjaro)

Screening and triage of adverse event reports for **Mounjaro (tirzepatide)** drawn from the
FDA Adverse Event Reporting System (FAERS).

## Purpose

This repository supports the intake, de-duplication, and case-level review of individual case
safety reports (ICSRs) mentioning tirzepatide, so that reports of interest can be flagged for
further pharmacovigilance assessment.

> **Not affiliated with the FDA or Eli Lilly.** FAERS data are spontaneous reports; they are not
> verified, do not establish causality, and cannot be used to calculate incidence rates.

## Data source

- **FAERS Quarterly Data Extract Files** — <https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html>
- Raw quarterly files (`DEMO`, `DRUG`, `REAC`, `OUTC`, `RPSR`, `THER`, `INDI`) are **not** tracked
  in this repo. Download them into `data/raw/` (see [`data/README.md`](data/README.md)).

## Repository structure

```
.
├── data/
│   ├── raw/          # Original FAERS quarterly extracts (gitignored)
│   └── processed/    # Cleaned / filtered working sets (gitignored)
├── notebooks/        # Exploratory analysis
├── src/              # Screening & de-duplication logic
├── output/           # Generated case listings, figures, reports (gitignored)
└── docs/             # Methods, screening criteria, data dictionary
```

## Workflow

1. Load the relevant FAERS quarterly extracts.
2. Filter to cases naming tirzepatide / Mounjaro (drug + active-ingredient matching).
3. De-duplicate across quarters using case IDs and case versions.
4. Apply screening criteria to flag cases of interest.
5. Export a review-ready case listing to `output/`.

## Screening criteria

Document the inclusion/exclusion rules and any Standardised MedDRA Queries (SMQs) used in
[`docs/`](docs/) so runs are reproducible and auditable.

## Data handling & privacy

FAERS extracts can contain narrative and demographic detail. Keep all raw and processed case-level
data out of version control (enforced by `.gitignore`). Do not commit any file containing
individual case data.
