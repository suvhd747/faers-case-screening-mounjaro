# FAERS Case Screening (Mounjaro)

Screening and triage of adverse event reports for **Mounjaro (tirzepatide)** drawn from the
FDA Adverse Event Reporting System (FAERS).

## Purpose

This repository was built to **select the individual case safety reports (ICSRs) used to write a
safety narrative package for Mounjaro (tirzepatide)**. It screens FAERS for serious US cases in
which Mounjaro is a suspect drug, assesses each against the current USPI, and picks a small set
of cases that together cover the range a narrative package has to demonstrate:

| Slot | What the case has to show |
|---|---|
| Expected | A serious reaction the label already lists |
| Unexpected | A serious reaction the label does not list, with minimal confounding |
| J2 judgment call | Hypoglycaemia with no insulin secretagogue or insulin on board |
| Confounded | Causality that genuinely cannot be attributed |
| Dechallenge / rechallenge | Withdrawal and, ideally, re-exposure information |

Everything else in the repo exists to make those five picks defensible: expectedness traced to
the label, screening terms verified against live data, and the limits of each case recorded
alongside it.

> **Not affiliated with the FDA or Eli Lilly.** FAERS data are spontaneous reports; they are not
> verified, do not establish causality, and cannot be used to calculate incidence rates.

## Data source

[`src/faers_screen.py`](src/faers_screen.py) reads the **openFDA `drug/event` API**
(<https://api.fda.gov/drug/event.json>), not the quarterly extract files. openFDA serves only the
latest version of each report, which supplies the cross-quarter de-duplication a raw
`DEMO`/`DRUG`/`REAC` pipeline would have to do by hand.

The quarterly extracts remain the fallback for anything the API does not expose
(<https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html>). If you download them, they go
in `data/raw/` (see [`data/README.md`](data/README.md)) and stay out of version control.

Expectedness is assessed against `mounjaro-uspi.pdf` (**Revised 04/2026**), parsed into
[`src/labeled_terms.py`](src/labeled_terms.py) with a section, evidence tier, and verbatim quote
per term.

## How it works

### Stage 1 — screening (`src/faers_screen.py`)

1. **Query** openFDA for serious US cases naming Mounjaro or tirzepatide, matching across brand
   name, medicinal product, generic name, and active substance. Brand name alone misses about a
   quarter of cases, because the `openfda` block is only populated when FDA drug harmonisation
   matched the reported product string.
2. **Pull** every case reporting a term in one of three screening groups — *unexpected*, *j2*
   (hypoglycaemia), and *expected*.
3. **De-duplicate** by `safetyreportid`.
4. **Exclude** Zepbound and compounded tirzepatide, and any case where Mounjaro is only a
   concomitant. openFDA cannot tie `drugcharacterization` to the Mounjaro entry at query time —
   its drug array is not nested — so suspect status is enforced in Python after the pull.
5. **Flag** each case: expectedness against the USPI, inferred dechallenge and coded rechallenge,
   multi-suspect and concomitant confounding, fatality, and missing data.
6. **Rank** most-informative first and write `output/candidates.csv`, with the full record for
   every exported case in `output/raw/<id>.json`.

### Stage 2 — selection (`src/select_cases.py`)

1. **Fill the five slots scarcest-first.** Supply is very uneven — over a thousand confounded
   cases, single digits of coded positive rechallenge — so filling a plentiful slot first can
   strand a scarce one.
2. **Gate on writability.** A case below 70% completeness across the fields a narrative paragraph
   needs is rejected whatever its flags say.
3. **Rank within each slot** on what that slot is for. "Cleanly unexpected" rewards a single acute
   event with few concomitants and penalises malignancies, whose latency is not derivable from a
   spontaneous report.
4. **Record the caveats.** Any pick resting on absent rather than positive evidence carries a
   `selection_caveat`. Writes `output/selected_cases.csv` — one row per slot with every screening
   column plus the slot, completeness, and caveat.

Scoring encodes what usually makes a good narrative case; it cannot weigh a reviewer's clinical
judgement. Any slot can therefore be **pinned** to a specific case in `PINNED`, or with
`--pin slot=id`. Pins are honoured regardless of rank, reserved before any slot is filled, and
validated against the screened set — an unknown id or slot exits non-zero rather than falling back
to an automatic pick that would look deliberate. Each pin records a reason, and the output marks
`selection_mode` as `auto` or `pinned`. Use `--no-pins` to see what the scoring alone would choose.

## Usage

Standard library only — no `pip install` required. Python 3.8+.

```bash
export OPENFDA_API_KEY=your_key_here     # optional; avoids anonymous rate limits

# Stage 1 — screen
python src/faers_screen.py                   # full screen -> output/candidates.csv
python src/faers_screen.py --counts          # reaction tallies only, no pull
python src/faers_screen.py --group j2        # run one screening group
python src/faers_screen.py --dump 12345678   # full JSON for one report id
python src/faers_screen.py --keep-nonsuspect # keep cases where Mounjaro is concomitant
python src/faers_screen.py --variants        # treat proposed granularity variants as labeled

# Stage 2 — select
python src/select_cases.py                   # one case per slot -> output/selected_cases.csv
python src/select_cases.py --depth 5         # show alternates per slot
python src/select_cases.py --pin j2=23719990 # force a slot to a case (repeatable)
python src/select_cases.py --no-pins         # ignore PINNED, select automatically

# Supporting
python src/variant_evidence.py               # empirical support for proposed variants
```

An API key is free from <https://open.fda.gov/apis/authentication/>. Without one the anonymous
limit is 1,000 requests/day, which a full screen approaches.

### Tests

```bash
python tests/test_smoke.py           # offline, synthetic records, no network
python tests/test_labeled_terms.py   # offline, checks the USPI term set is traceable
python tests/test_schema_live.py     # live: openFDA field names and screening terms
```

Run the live check after touching any field name or screening term. It exists because two classes
of bug are invisible in the output: a field name that does not exist reads as an empty column, and
a screening term that is not a real MedDRA PT reads as a rare event. Both had occurred —
`drugdechal`/`drugrechal` are not openFDA fields, and `Pulmonary aspiration` is not a PT.

## Repository structure

```
.
├── data/
│   ├── raw/          # Original FAERS quarterly extracts (gitignored)
│   └── processed/    # Cleaned / filtered working sets (gitignored)
├── notebooks/        # Exploratory analysis
├── src/
│   ├── faers_screen.py     # Stage 1: screening, de-duplication, flagging
│   ├── labeled_terms.py    # USPI-derived labeled terms, with provenance
│   ├── select_cases.py     # Stage 2: narrative package selection
│   └── variant_evidence.py # Empirical support for granularity variants
├── tests/            # Offline smoke tests + live schema and term checks
├── output/           # Generated case data (gitignored)
│   ├── candidates.csv       # every screened case
│   ├── selected_cases.csv   # the five narrative-package picks
│   └── raw/<id>.json        # full record per exported case
├── mounjaro-uspi.pdf # Source label, Revised 04/2026
└── docs/
    ├── screening-criteria.md  # inclusion, exclusion, flags, ranking
    └── uspi-expectedness.md   # what counts as labeled, and why
```

## Methods documentation

- [`docs/screening-criteria.md`](docs/screening-criteria.md) — inclusion and exclusion rules, term
  groups, flag definitions, the dechallenge inference, and the ranking score.
- [`docs/uspi-expectedness.md`](docs/uspi-expectedness.md) — how expectedness is decided against
  the label, the decisions taken and their reasoning, and the questions still open.

Change the code and these documents together.

## Interpreting the output

Four things about FAERS shape what the package can claim:

- **No narrative text.** Public FAERS data are entirely coded. Case narratives written from this
  CSV are reconstructions from structured fields.
- **No event onset date.** `onset_proxy_days` is therapy start → report receipt, an *upper bound*
  on time to onset. Do not present it as time to onset, and note that a case with more than one
  exposure period (see `exposure_periods`) spans a stop and restart.
- **No coded dechallenge.** `dechallenge_inferred` is derived from action-taken-with-drug plus
  reaction outcome. `rechallenge` is the one that is genuinely coded.
- **Expectedness is a screening aid.** Flags are traceable to the label, but every call that
  matters should be confirmed against the PDF.

Field sparsity is high — measure it on the current pull before promising per-case detail.

## Data handling & privacy

FAERS extracts contain demographic detail at case level. Keep all raw and processed case-level
data out of version control (enforced by `.gitignore`, which excludes `output/`, any `raw/`
directory, `*.csv`, and `*.json`). Do not commit any file containing individual case data.
