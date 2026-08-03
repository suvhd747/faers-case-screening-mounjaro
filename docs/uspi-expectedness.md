# Expectedness against the USPI

Source label: `mounjaro-uspi.pdf`, **Revised 04/2026**, Initial U.S. Approval 2022.
Machine-readable term set: [`src/labeled_terms.py`](../src/labeled_terms.py).

Under 21 CFR 314.80, "unexpected" means an adverse reaction not listed in the
current labeling. This document records how that determination is made here,
what is sourced, and what still needs a human decision.

## What the label contains

| Section | Content relevant to screening |
|---|---|
| Boxed warning | Thyroid C-cell tumors in rats; MTC risk in humans undetermined |
| 4 Contraindications | Personal/family history of MTC or MEN 2; known serious hypersensitivity to tirzepatide |
| 5.1–5.10 Warnings | Thyroid C-cell tumors, acute pancreatitis, hypoglycemia with insulin secretagogues or insulin, hypersensitivity, acute kidney injury from volume depletion, severe GI reactions, diabetic retinopathy, acute gallbladder disease, pulmonary aspiration, pen sharing |
| 6.1 Clinical trials | Table 1 common reactions with rates; hypoglycemia tables; acute pancreatitis; heart rate increase; hypersensitivity; injection site reactions; gallbladder disease; dysesthesia; dysgeusia; amylase/lipase increase |
| 6.2 Postmarketing | anaphylaxis, angioedema; acute/hemorrhagic/necrotizing pancreatitis, ileus, intestinal obstruction, severe constipation incl. fecal impaction; pulmonary aspiration; acute renal failure or worsening chronic renal failure; alopecia |

**48 labeled terms** carry provenance: 1 BOXED, 17 WARNING, 20 TRIAL, 10
POSTMARKETING. Tier is recorded because "Table 1 at 18%" and "a postmarketing
report of unknown frequency" are both *labeled* but are not equally informative.

The `label_sections` column in the case listing shows which sections cover each
case's reported terms.

## Audit of the previous hand-typed list

All 45 terms in the original `LABELED_PT` are supported by the label — nothing
had to be removed. Three severe-hypoglycemia PTs were added (`Hypoglycaemic
coma`, `Hypoglycaemic seizure`, `Hypoglycaemic unconsciousness`), covered by
5.3's "including severe hypoglycemia".

No term in `UNEXPECTED_TERMS` is contradicted by a string match in the labeled
set. `Pancreatic carcinoma` (46 cases) appears nowhere in the label and is
correctly screened as unexpected. Severe cutaneous reactions (SJS, TEN, DRESS,
erythema multiforme) are correctly unexpected — 6.2's only dermatologic term is
alopecia. There is no hepatic, hematologic, psychiatric, or non-retinopathy
ocular content in the label, so those groups stand.

## Administrative terms

28 medication-error and product-use PTs are excluded from `unlabeled_terms` and
reported in a separate `administrative_terms` column. They are not adverse
reactions and say nothing about expectedness. This removes 394 occurrences
across 16 distinct PTs from the current pull, led by `Off label use` (237),
`Inappropriate schedule of product administration` (43), and `Drug ineffective`
(30). A case reporting nothing but administrative PTs is flagged `ADMIN-ONLY`.

## Decided: only observed human reactions count as labeled

**Decision (2026-08-02).** Expectedness counts only reactions the label reports
as observed in humans. Animal findings and mechanistic cautions do not make a
human case expected, however prominently they appear in the label.

**Consequence: thyroid malignancies stay UNEXPECTED.** Section 5.1 is explicit —

> In both sexes of **rats**, tirzepatide caused a dose-dependent and
> treatment-duration-dependent increase in the incidence of thyroid C-cell
> tumors (adenomas and carcinomas)... **It is unknown whether MOUNJARO causes
> thyroid C-cell tumors, including medullary thyroid carcinoma (MTC), in
> humans** as human relevance of tirzepatide-induced rodent thyroid C-cell
> tumors has not been determined.

The boxed warning states an unknown risk, not an observed effect, so a human
thyroid cancer report is not a labeled human reaction. `thyroid c-cell tumour`
moved out of `LABELED` into `NONCLINICAL_ONLY`, which records the reasoning and
the quote. The labeled set is now 47 terms and no longer has a BOXED tier.

This decision cut in the opposite direction from the case-count impact — it
keeps 593 unexpected-target cases rather than reducing to 562 — and it exposed
a matching bug that had been suppressing thyroid cases entirely (below).

## Dead screening terms

Two entries were not MedDRA preferred terms and therefore matched **nothing**,
which is invisible in the output because zero hits looks exactly like a rare
event:

| Dead term | FAERS-wide | Real PT | Cases recovered |
|---|---|---|---|
| `Medullary thyroid carcinoma` | 0 | `Medullary thyroid cancer` | 23 |
| `Pulmonary aspiration` (the label's own wording, 5.9) | 0 | `Aspiration` | 25 |

Six further thyroid malignancy PTs were never queried at all. With the thyroid
decision above making these unexpected by definition, the gap mattered:

`Papillary thyroid cancer` (26), `Thyroid neoplasm` (14), `Follicular thyroid
cancer` (3), `Anaplastic thyroid cancer` (3), `Thyroid cancer recurrent` (3),
`Thyroid cancer metastatic` (2).

Papillary, follicular, and anaplastic tumours are follicular-cell, not C-cell,
derived. They are screened because no thyroid malignancy is a labeled human
reaction — not because the boxed warning implicates them. Drop them if the
package is specifically about the C-cell signal.

`tests/test_schema_live.py` now queries every screening term FAERS-wide to
separate "not a real PT" from "real but rare for MOUNJARO". Five terms are
genuinely zero for MOUNJARO and correctly reported as such rather than as
failures: Toxic epidermal necrolysis, Erythema multiforme, Agranulocytosis,
Self-injurious behaviour, Pancreatitis haemorrhagic.

## Decided: the bar is observed in humans *taking MOUNJARO*

**Decision (2026-08-03).** Refinement of the above. A GLP-1 receptor agonist
class finding, a general glycaemic phenomenon, or a precaution about
pre-existing disease does not make a MOUNJARO case expected. Four terms moved
out of `LABELED` into `CLASS_OR_MECHANISM_ONLY`:

| Term | Section | Why it fails the bar |
|---|---|---|
| Cholecystitis | 5.8 | Named only in "reported in **GLP-1 receptor agonist** trials and postmarketing". The MOUNJARO-specific sentence lists cholelithiasis, biliary colic, cholecystectomy — not cholecystitis. |
| Aspiration | 5.9, 6.2 | Both mentions say "in patients receiving **GLP-1 receptor agonists**". The MOUNJARO sentences concern risk *mitigation*, not observation. |
| Gastroparesis | 5.6 | "MOUNJARO is **not recommended in patients with** severe gastroparesis" — a precaution about pre-existing disease. |
| Diabetic retinopathy | 5.7 | Attributed to "rapid improvement in glucose control" generally; MOUNJARO "has **not been studied**" in the relevant populations. |

5.8 is the instructive case: the label has both a class sentence and a
MOUNJARO-specific one, and only the terms in the MOUNJARO sentence stay labeled.
Their tier moved from WARNING to TRIAL to reflect that.

The labeled set is now **43 terms** — 23 TRIAL, 10 POSTMARKETING, 10 WARNING.
No BOXED tier.

**Impact:** 69 cases report a now-unlabeled term (Cholecystitis 53, Aspiration 9,
Diabetic retinopathy 8); 17 of them lose `ALL-LABELED`.

Note that Cholecystitis, Gastroparesis and Aspiration remain in the `expected`
*screening group* — they are still worth pulling as serious events central to
the product's GI profile — but they are no longer treated as labeled. The group
name is now a description of screening intent, not of expectedness. Whether
these should additionally become `UNEXPECTED_TERMS` targets (which would give
them the `UNEXPECTED-TARGET` triage flag) is a curation choice about the Part 6
package, not a consequence of the rule, and has been left alone. The
`unlabeled_terms` column already captures them.

## Decided: mechanism statements do not list a reaction

**Decision (2026-08-03).** A statement describing how a reaction arises explains
a listed reaction rather than listing one. Two label passages fail on this:

- 5.5 — GI reactions "leading to **dehydration**", the pathway to acute kidney
  injury
- 12.2 — "MOUNJARO **delays gastric emptying**", a pharmacodynamic property

Both are Mounjaro-specific and human, so they pass the observed-in-humans bar;
they fail because a mechanism is not a reaction entry. **Dehydration** (189),
**Impaired gastric emptying** (288) and **Gastrointestinal hypomotility** (115)
stay unlabeled — 404 cases. Recorded in `REJECTED_VARIANTS` so the reasoning is
not relitigated, along with `weight decreased` (efficacy endpoint) and the two
cholecystitis variants the 5.8 decision made moot.

## Coverage: the gastroparesis family

Delayed gastric emptying is part of what occurs in gastroparesis, so these PTs
are one clinical entity. Reporters overwhelmingly avoid the label's term:

| PT | Cases | Was screened? |
|---|---|---|
| Gastroparesis | 2 | yes |
| Impaired gastric emptying | 1,017 | **no** |
| Gastrointestinal hypomotility | 310 | **no** |
| Gastrointestinal motility disorder | 7 | **no** |

Screening on `Gastroparesis` alone reached **2 of 1,336 cases**. All four are now
screening targets. This is the same failure as `Pulmonary aspiration` →
`Aspiration`: querying the label's vocabulary instead of the vocabulary
reporters use. None of the four are labeled, so they surface in
`unlabeled_terms` rather than as expected events.

## Evidence for the remaining variants — without MedDRA

MedDRA is unavailable, so [`src/variant_evidence.py`](../src/variant_evidence.py)
substitutes an empirical test: if two PTs name the same concept, cases reporting
them should carry similar *other* reactions. Each variant is profiled against
every candidate target by cosine similarity on co-reported term frequencies and
reported **by rank**.

Rank is what matters. Unrelated GI terms baseline at 0.60–0.84 on this data
(abdominal pain vs ileus = 0.836), so an absolute score inside that band is not
evidence.

| Variant | Cases | Target | Rank | Cosine | Read |
|---|---|---|---|---|---|
| Blood glucose decreased | 129 | hypoglycaemia | **1** | 0.852 | Strongest — next best 0.544, and outside the GI cluster |
| Abdominal pain upper | 112 | abdominal pain | **1** | 0.937 | Thin margin over baseline; clinical relationship is the real argument |
| Small intestinal obstruction | 88 | intestinal obstruction | **1** | 0.823 | Supported |
| Large intestinal obstruction | 15 | intestinal obstruction | **1** | 0.703 | Inside the baseline band — accept clinically, not on this |
| Renal impairment | 79 | ~~acute kidney injury~~ → renal failure | 2 → 1 | 0.812 / 0.820 | **Retargeted**; both labeled, so outcome unchanged |
| Abdominal pain lower | 8 | abdominal pain | — | — | Too sparse to test |
| Subileus | 0 | ileus | — | — | Zero impact |
| Renal failure acute | 0 | renal failure | — | — | Zero impact |
| Pancreatitis chronic | 3 | pancreatitis | — | — | Different entity; recommend reject |

The method shows clinical company, not MedDRA parentage — a sibling term under
the same syndrome also ranks 1st. It supports a human decision; it does not
replace one.

## Decided: granularity variants — 8 accepted, 1 rejected

**Decision (2026-08-03).** MedDRA is unavailable, so each variant was tested
empirically by [`src/variant_evidence.py`](../src/variant_evidence.py) and
decided on that evidence plus the clinical relationship.

**Accepted into `LABELED`**, carrying the section and tier of the concept they
express:

| PT | Cases | Expresses | Basis |
|---|---|---|---|
| Blood glucose decreased | 129 | hypoglycaemia (6.1) | Table 2's own operational measure of the labeled reaction is "Blood glucose <54 mg/dL". Rank 1, cos 0.852 vs 0.544 next — widest margin in the set. |
| Abdominal pain upper | 112 | abdominal pain (6.1) | Narrower PT. Rank 1, cos 0.937, though the GI cluster baselines high. |
| Small intestinal obstruction | 88 | intestinal obstruction (6.2) | Narrower PT. Rank 1, cos 0.823 over 123 cases. |
| Large intestinal obstruction | 15 | intestinal obstruction (6.2) | Narrower PT. Rank 1 but cos 0.703 is inside the baseline band — accepted on the clinical relationship. |
| Abdominal pain lower | 8 | abdominal pain (6.1) | Narrower PT. Too sparse to test; accepted clinically. |
| Renal impairment | 79 | renal failure (6.2) | **Retargeted** from acute kidney injury: evidence put renal failure first (0.820) and AKI second (0.812). Both labeled, so the outcome is unchanged. |
| Subileus | 0 | ileus (6.2) | Narrower PT. No cases under the current filter. |
| Renal failure acute | 0 | renal failure (6.2) | Synonym. No cases under the current filter. |

**Rejected**: `Pancreatitis chronic` (3 cases). The label addresses *acute*
pancreatitis in 5.2, and 6.2's haemorrhagic and necrotising forms. Chronic
pancreatitis is a distinct entity rather than a narrower expression of the
labeled one, so it does not inherit the labeling. Recorded in
`REJECTED_VARIANTS`.

`Blood glucose decreased` stays in `HYPO_TERMS` regardless of its labeling.
The J2 case type turns on the *absence of a secretagogue*, not on the term being
unlabeled — 5.3 attributes hypoglycaemia risk specifically to concomitant
insulin secretagogue or insulin use, which is what makes hypoglycaemia without
one worth screening.

`PROPOSED_VARIANTS` and `OPEN_QUESTIONS` are now empty. That is a statement, not
an omission: every expectedness question raised against the 04/2026 label has
been decided, and each decision sits in `DECIDED` with its reasoning. Both lists
should refill at the next label revision.

## Effect on the ALL-LABELED count

| Configuration | Cases |
|---|---|
| Previous hand-typed list | 894 |
| Label-derived terms | 898 |
| + administrative PTs stripped | 961 |
| + proposed variants accepted | 1,217 |

## Maintenance

`labeled_terms.py` is pinned to label revision 04/2026 — recorded in the module
docstring. The label's own "Recent Major Changes" block shows 5.6 and 5.10 were
revised in 12/2025 and 01/2026, so this document goes stale on each label
revision. Re-derive when the USPI changes.

[`tests/test_labeled_terms.py`](../tests/test_labeled_terms.py) enforces the
structure — every term traceable to a section, tier, and quote; variants kept
separate and off by default; no term both labeled and unexpected; administrative
PTs kept out of `unlabeled_terms`. It cannot verify a quote is faithful to the
PDF. That is a human review job.
