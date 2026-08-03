# Screening criteria

Inclusion, exclusion, and flagging rules applied by [`src/faers_screen.py`](../src/faers_screen.py).
Change the code and this document together — the README makes reproducibility a
requirement of this repo.

Data source: openFDA `drug/event` endpoint (<https://api.fda.gov/drug/event.json>).
openFDA serves only the **latest version** of each report, which is what performs
the cross-quarter de-duplication that a raw FAERS quarterly-extract pipeline
would have to do by hand.

## Inclusion

A case is pulled if **all** of the following hold.

| Criterion | Implementation |
|---|---|
| Names Mounjaro / tirzepatide | OR across `patient.drug.openfda.brand_name`, `patient.drug.medicinalproduct`, `patient.drug.openfda.generic_name`, `patient.drug.activesubstance.activesubstancename` |
| United States | `occurcountry:"US"` |
| Serious | `serious:1` |
| Reaction matches a target PT | `patient.reaction.reactionmeddrapt` in one of the three term groups below |

**Why the product clause is an OR.** The `openfda.*` block is only populated when
FDA's drug harmonisation matched the reported product string. Searching
`brand_name` alone returns 8,232 cases; the four-field OR returns 10,919 — about
a quarter of cases name the product in a form harmonisation missed.

## Exclusion

| Rule | Reason |
|---|---|
| Any product string contains `zepbound`, `compounded`, `compounding` | Different product, or unapproved compounded tirzepatide. Flagged `EXCLUDE:<term>` and dropped. |
| Mounjaro is not the suspect drug | Flagged `NOT-SUSPECT` and dropped. Override with `--keep-nonsuspect`. |

**Why suspect status is enforced after the pull, not in the query.** openFDA
stores `patient.drug` as a flat array, not a nested one, so
`patient.drug.drugcharacterization:1` is satisfied by *any* drug in the report —
it cannot be tied to the Mounjaro entry. In a 100-case sample of the base filter,
87 cases had Mounjaro present only as a concomitant or interacting drug. The
query keeps `drugcharacterization:1` as a cheap prefilter (it never excludes a
true positive, since a suspect Mounjaro entry satisfies it), and
`_mounjaro_entries()` establishes real suspect status in Python.

A report may list the product twice, once as suspect and once as concomitant.
The suspect entry is preferred so suspect status is not lost to array ordering.

## Term groups

| Group | Purpose | Count |
|---|---|---|
| `unexpected` | Serious PTs not in the 04/2026 USPI — hepatic, severe cutaneous, haematologic, psychiatric, ocular, and other systems | 31 |
| `j2` | Hypoglycaemia PTs, for the no-secretagogue case type | 5 |
| `expected` | Serious but labeled PTs, for contrast cases | 14 |

MedDRA preferred terms use British spellings (`Hypoglycaemia`, `Diarrhoea`).
Do not "correct" them — exact-match screening will silently return nothing.

## Flags

| Flag | Meaning |
|---|---|
| `NOT-SUSPECT` | Mounjaro present but not characterised as suspect (excluded by default) |
| `FATAL` | Death seriousness criterion, or any reaction outcome of Fatal |
| `UNEXPECTED-TARGET` | At least one PT from the `unexpected` group |
| `J2-CANDIDATE` | A hypoglycaemia PT with **no** insulin or secretagogue among the other drugs |
| `DECHALLENGE+` | Inferred positive dechallenge — see below |
| `RECHALLENGE+` | `drugrecurreadministration = 1` on the Mounjaro entry (coded, not inferred) |
| `MULTI-SUSPECT` | Another drug also characterised as suspect |
| `CONFOUNDED` | Five or more concomitant medications |
| `ALL-LABELED` | Every reported PT appears in the labeled-term list |
| `NO-CONMEDS` | No concomitant medications reported |
| `NO-START-DATE` | No `drugstartdate`, so no onset proxy can be computed |

## Dechallenge and rechallenge

**FAERS codes no dechallenge result.** The E2B fields that exist are:

- `actiondrug` (B.4.k.16) — action taken with drug: 1 withdrawn, 2 dose reduced,
  3 dose increased, 4 dose not changed, 5 unknown, 6 not applicable
- `drugrecurreadministration` (B.4.k.17.1) — did the reaction recur on
  readministration: 1 yes, 2 no, 3 unknown

`rechallenge` reports `drugrecurreadministration` verbatim.
`dechallenge_inferred` is **derived**, and the column name says so:

| `actiondrug` | Reaction outcome | Result |
|---|---|---|
| 1 or 2 | any of recovered / recovering | Positive (inferred) |
| 1 or 2 | any of not recovered / fatal | Negative (inferred) |
| 1 or 2 | otherwise | Not assessable |
| anything else | — | blank |

Never present `dechallenge_inferred` as a reported dechallenge in the package.
It is a screening aid; the causality assessment is made by hand.

> Earlier revisions of this script read `drugdechal` and `drugrechal`. Neither
> field exists in openFDA, so both columns were empty in 100% of rows, the
> `DECHALLENGE+` / `RECHALLENGE+` flags never fired, and ten genuine coded
> positive rechallenges were reported as zero.
> [`tests/test_schema_live.py`](../tests/test_schema_live.py) now verifies every
> field name against live data and refuses to let those names come back.

## Ranking

Rows are sorted by a screening score (most informative first):

```
FATAL              +5
UNEXPECTED-TARGET  +4
J2-CANDIDATE       +4
RECHALLENGE+       +3
DECHALLENGE+       +2
MULTI-SUSPECT      +1
NO-START-DATE      -1
```

This is a triage order for human review, not a causality score.

## Known limits

- `MAX_PAGES_PER_TERM` caps a term at 1,000 records. Truncation is reported on
  stderr rather than passing silently.
- `onset_proxy_days` is `drugstartdate` → `receivedate`. FAERS has no event
  onset date, so this is an **upper bound** on time to onset, not time to onset.
- Field sparsity limits how much of a WHO-UMC assessment is possible per case.
  Measure it on the current pull before promising narrative detail.
- The labeled-term list is a screening aid. Every expectedness call must still
  be confirmed by hand against the USPI — see
  [`uspi-expectedness.md`](uspi-expectedness.md) for what is sourced and what
  is still an open judgment call.
- Reports of the same underlying case from multiple senders are not merged;
  de-duplication is by `safetyreportid` only.
