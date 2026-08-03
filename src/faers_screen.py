#!/usr/bin/env python3
"""
faers_screen.py — candidate case screening for the MOUNJARO safety narrative package.

Pulls serious US cases naming MOUNJARO as a suspect drug from the openFDA
drug/event endpoint, deduplicates them, extracts the fields a case narrative
needs, and flags each case against the five target case types.

Standard library only. No pip install required.

USAGE
    export OPENFDA_API_KEY=your_key_here        # optional but recommended
    python src/faers_screen.py                  # full screen -> output/candidates.csv
    python src/faers_screen.py --counts         # reaction tallies only, no pull
    python src/faers_screen.py --group j2       # run one group
    python src/faers_screen.py --dump 12345678  # full JSON for one report id

OUTPUT
    output/candidates.csv       one row per deduplicated case, with flags
    output/raw/<id>.json        full record for every case written to the CSV

CAVEATS THAT AFFECT YOUR WRITE-UP
  * openFDA returns only the latest version of each report.
  * There is NO free-text narrative in FAERS public data. Every field here is
    coded. Your narratives are reconstructions from structured data.
  * There is no event onset date. onset_proxy_days below is drugstartdate ->
    receivedate, which is an upper bound on time to onset, not time to onset.
    Do not present it as time to onset in the package.
  * FAERS codes NO dechallenge result. dechallenge_inferred is derived from
    action taken with the drug (E2B B.4.k.16) plus reaction outcome, and is a
    screening inference only — never present it as a reported dechallenge.
    Rechallenge (drugrecurreadministration, B.4.k.17.1) IS coded, and the
    rechallenge column reports it verbatim.
  * openFDA drug arrays are NOT nested, so a query cannot tie
    drugcharacterization to the MOUNJARO entry. Suspect status is therefore
    enforced in Python after the pull; cases where MOUNJARO is only a
    concomitant are dropped. Use --keep-nonsuspect to inspect them.
  * Flags are screening aids. Every expectedness call still has to be made by
    hand against the USPI, and the labeled-term list here is not exhaustive.
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labeled_terms

API = "https://api.fda.gov/drug/event.json"
API_KEY = os.environ.get("OPENFDA_API_KEY", "")
PAGE = 100
# 30 pages = 3,000 cases/term. Pancreatitis alone is 1,085 under the broadened
# product clause, so the old cap of 10 was dropping cases. pull_term() warns on
# stderr if any term ever exceeds this — do not let that warning pass.
MAX_PAGES_PER_TERM = 30
SLEEP = 0.3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, "output")
RAWDIR = os.path.join(OUTDIR, "raw")

# Base filter: MOUNJARO named anywhere in the report, US, serious.
#
# The product clause is an OR across four fields on purpose. The openfda.*
# block is only populated when FDA's drug harmonisation matched the reported
# product string, so brand_name alone silently drops unharmonised reports
# (8,232 vs 10,919 cases as of the 2026-08 data — roughly a quarter missed).
#
# drugcharacterization:1 is kept only as a cheap prefilter. Because the drug
# array is not nested it can be satisfied by any drug in the report, so it
# never excludes a true positive but does not establish suspect status either.
# _mounjaro_entries() and the NOT-SUSPECT flag do that after the pull.
PRODUCT_CLAUSE = (
    '(patient.drug.openfda.brand_name:"MOUNJARO"'
    '+patient.drug.medicinalproduct:"MOUNJARO"'
    '+patient.drug.openfda.generic_name:"TIRZEPATIDE"'
    '+patient.drug.activesubstance.activesubstancename:"TIRZEPATIDE")'
)

BASE = (
    PRODUCT_CLAUSE
    + "+AND+patient.drug.drugcharacterization:1"
    + "+AND+occurcountry:\"US\""
    + "+AND+serious:1"
)

# ---------------------------------------------------------------------------
# Screening term groups. MedDRA PTs use British spellings — do not "correct".
# ---------------------------------------------------------------------------

UNEXPECTED_TERMS = [
    # hepatic
    "Drug-induced liver injury", "Hepatic failure", "Hepatitis acute",
    "Hepatotoxicity", "Liver injury", "Jaundice",
    # severe cutaneous
    "Stevens-Johnson syndrome", "Toxic epidermal necrolysis",
    "Drug reaction with eosinophilia and systemic symptoms",
    "Erythema multiforme",
    # haematologic
    "Thrombocytopenia", "Neutropenia", "Agranulocytosis", "Pancytopenia",
    # psychiatric
    "Suicidal ideation", "Suicide attempt", "Completed suicide", "Depression",
    "Self-injurious behaviour",
    # ocular (other than diabetic retinopathy)
    "Optic ischaemic neuropathy", "Blindness", "Visual impairment",
    # other systems
    "Rhabdomyolysis", "Interstitial lung disease", "Pneumonitis",
    "Seizure", "Atrial fibrillation", "Ventricular tachycardia",
    "Pancreatic carcinoma",
    # Thyroid malignancies. Unexpected by decision: 5.1's C-cell tumour finding
    # is in rats with human relevance undetermined, so it does not make a human
    # thyroid cancer report expected. See labeled_terms.NONCLINICAL_ONLY.
    #
    # "Medullary thyroid carcinoma" was in this list and returns 0 cases — it is
    # not a MedDRA PT. The real term is "Medullary thyroid cancer" (23 cases).
    # The other PTs below were never queried and account for 74 more cases.
    # Papillary/follicular/anaplastic are follicular-cell, not C-cell, tumours;
    # they are screened because no thyroid malignancy is a labeled human
    # reaction, not because the boxed warning implicates them.
    "Thyroid cancer", "Medullary thyroid cancer", "Papillary thyroid cancer",
    "Follicular thyroid cancer", "Anaplastic thyroid cancer",
    "Thyroid cancer metastatic", "Thyroid cancer recurrent", "Thyroid neoplasm",
]

HYPO_TERMS = [
    "Hypoglycaemia", "Hypoglycaemic coma", "Hypoglycaemic seizure",
    "Hypoglycaemic unconsciousness", "Blood glucose decreased",
]

EXPECTED_SERIOUS_TERMS = [
    "Pancreatitis acute", "Pancreatitis", "Pancreatitis necrotising",
    "Pancreatitis haemorrhagic", "Acute kidney injury", "Renal failure",
    "Anaphylactic reaction", "Angioedema", "Ileus", "Intestinal obstruction",
    "Cholecystitis", "Cholelithiasis",
    # Gastroparesis family. Delayed gastric emptying is part of what occurs in
    # gastroparesis, so these are one clinical entity reported under several
    # PTs — and reporters overwhelmingly avoid the term the label uses:
    #   Gastroparesis                        2 cases
    #   Impaired gastric emptying        1,017 cases
    #   Gastrointestinal hypomotility      310 cases
    #   Gastrointestinal motility disorder   7 cases
    # Screening only on "Gastroparesis" reached 2 of 1,336. None of these are
    # labeled (5.6 is a precaution about pre-existing disease, and 12.2's
    # delayed gastric emptying is a mechanism statement), so they are pulled for
    # review and reported in unlabeled_terms.
    "Gastroparesis", "Impaired gastric emptying", "Gastrointestinal hypomotility",
    "Gastrointestinal motility disorder",
    # The label says "pulmonary aspiration" (5.9) but that is not a MedDRA PT —
    # it returns 0 cases across all of FAERS. The PT is "Aspiration" (25 cases
    # under this filter). Screening on the label's wording found nothing.
    "Aspiration",
]

GROUPS = OrderedDict([
    ("unexpected", UNEXPECTED_TERMS),
    ("j2", HYPO_TERMS),
    ("expected", EXPECTED_SERIOUS_TERMS),
])

# Terms labeled in the 04/2026 USPI. Sourced from labeled_terms.py, where every
# entry carries its label section, evidence tier, and verbatim supporting phrase.
# INCLUDE_VARIANTS pulls in the proposed granularity variants (e.g. treating
# "Impaired gastric emptying" as covered by the gastroparesis labeling) — those
# are unreviewed judgment calls, so they are off unless --variants is passed.
INCLUDE_VARIANTS = False
LABELED_PT = labeled_terms.labeled_pt()

SECRETAGOGUE_INSULIN = [
    "insulin", "glargine", "lispro", "aspart", "degludec", "detemir",
    "glulisine", "humalog", "novolog", "novorapid", "lantus", "levemir",
    "tresiba", "toujeo", "basaglar", "humulin", "novolin", "semglee",
    "glipizide", "glimepiride", "glyburide", "glibenclamide", "gliclazide",
    "chlorpropamide", "tolbutamide", "tolazamide", "repaglinide",
    "nateglinide", "glucotrol", "amaryl", "diabeta", "glynase", "prandin",
    "starlix", "glucovance", "metaglip", "duetact", "avandaryl",
]

EXCLUDE_PRODUCT = ["zepbound", "compounded", "compounding"]

# ---------------------------------------------------------------------------
# Code lookups
# ---------------------------------------------------------------------------

QUALIFICATION = {"1": "Physician", "2": "Pharmacist", "3": "Other health professional",
                 "4": "Lawyer", "5": "Consumer or non-health professional"}
SEX = {"1": "Male", "2": "Female"}
AGE_UNIT = {"800": "decade", "801": "year", "802": "month", "803": "week",
            "804": "day", "805": "hour"}
OUTCOME = {"1": "Recovered/resolved", "2": "Recovering/resolving",
           "3": "Not recovered/not resolved", "4": "Recovered with sequelae",
           "5": "Fatal", "6": "Unknown"}

# E2B B.4.k.16 — action taken with drug. This is what FAERS actually codes;
# there is no dechallenge field. (The earlier drugdechal/drugrechal fields this
# script used do not exist in openFDA and were always empty.)
ACTIONDRUG = {"1": "Drug withdrawn", "2": "Dose reduced", "3": "Dose increased",
              "4": "Dose not changed", "5": "Unknown", "6": "Not applicable"}
# Actions that constitute a dechallenge (exposure stopped or reduced).
DECHALLENGE_ACTIONS = {"1", "2"}
# Reaction outcomes consistent with / against abatement after a dechallenge.
OUTCOME_ABATED = {"1", "2"}          # recovered, recovering
OUTCOME_NOT_ABATED = {"3", "5"}      # not recovered, fatal

# E2B B.4.k.17.1 — did the reaction recur on readministration?
RECHALLENGE = {"1": "Positive (reaction recurred)",
               "2": "Negative (reaction did not recur)",
               "3": "Unknown"}

REPORT_TYPE = {"1": "Spontaneous", "2": "Report from study", "3": "Other",
               "4": "Not available to sender"}
SERIOUSNESS_FIELDS = [
    ("seriousnessdeath", "Death"),
    ("seriousnesslifethreatening", "Life-threatening"),
    ("seriousnesshospitalization", "Hospitalization / prolongation"),
    ("seriousnessdisabling", "Disability or incapacity"),
    ("seriousnesscongenitalanomali", "Congenital anomaly"),
    ("seriousnessother", "Other medically important condition"),
]


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

def fetch(search, limit=PAGE, skip=0, count=None, retries=4):
    """One openFDA call. Returns parsed JSON, or None on a 404 (no matches)."""
    params = ["search=" + search]
    if count:
        params.append("count=" + count)
    else:
        params.append("limit=%d" % limit)
        if skip:
            params.append("skip=%d" % skip)
    if API_KEY:
        params.append("api_key=" + API_KEY)
    url = API + "?" + "&".join(params)

    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None                      # openFDA uses 404 for zero hits
            if e.code in (429, 500, 502, 503) and attempt < retries - 1:
                wait = 2 ** attempt
                sys.stderr.write("  HTTP %d, retrying in %ds\n" % (e.code, wait))
                time.sleep(wait)
                continue
            sys.stderr.write("  HTTP %d on %s\n" % (e.code, url))
            return None
        except Exception as e:                   # noqa: BLE001
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            sys.stderr.write("  %s\n" % e)
            return None
    return None


def pull_term(term):
    """All records for one reaction PT under the base filter.

    Warns on stderr when a term has more cases than MAX_PAGES_PER_TERM can
    reach, so a truncated pull never looks like a complete one.
    """
    q = BASE + '+AND+patient.reaction.reactionmeddrapt:"%s"' % urllib.parse.quote_plus(term)
    out, skip, total = [], 0, 0
    for _ in range(MAX_PAGES_PER_TERM):
        data = fetch(q, skip=skip)
        if not data or "results" not in data:
            break
        out.extend(data["results"])
        total = data.get("meta", {}).get("results", {}).get("total", 0)
        skip += PAGE
        if skip >= total:
            break
        time.sleep(SLEEP)
    if total > PAGE * MAX_PAGES_PER_TERM:
        sys.stderr.write(
            "  TRUNCATED: %s has %d cases, pulled %d "
            "(raise MAX_PAGES_PER_TERM)\n" % (term, total, len(out)))
    return out


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------

def _drug_name(d):
    name = (d.get("medicinalproduct") or "").strip()
    if not name:
        subs = d.get("activesubstance") or {}
        name = (subs.get("activesubstancename") or "").strip()
    return name


def _product_blob(d):
    """Every product string openFDA gives for one drug entry, lowercased."""
    of = d.get("openfda") or {}
    subs = d.get("activesubstance") or {}
    return " ".join([
        _drug_name(d),
        " ".join(of.get("brand_name", [])),
        " ".join(of.get("generic_name", [])),
        " ".join(of.get("substance_name", [])),
        subs.get("activesubstancename") or "",
    ]).lower()


def _is_mounjaro(d):
    """True for a MOUNJARO entry. Tirzepatide counts, Zepbound never does —
    both are tirzepatide, but Zepbound cases belong to a different product."""
    blob = _product_blob(d)
    if "zepbound" in blob:
        return False
    return "mounjaro" in blob or "tirzepatide" in blob


def _mounjaro_entries(drugs):
    """All MOUNJARO entries, plus the one to describe the exposure with.

    A report can list the product more than once (e.g. once as suspect and
    once as concomitant). Prefer a suspect entry so suspect status is not lost
    to array ordering.
    """
    entries = [d for d in drugs if _is_mounjaro(d)]
    primary = next((d for d in entries if d.get("drugcharacterization") == "1"),
                   entries[0] if entries else None)
    return entries, primary


def _days_between(start, end):
    """YYYYMMDD strings -> integer days, or None if either is unusable."""
    if not start or not end or len(start) != 8 or len(end) != 8:
        return None
    try:
        import datetime
        s = datetime.date(int(start[:4]), int(start[4:6]), int(start[6:]))
        e = datetime.date(int(end[:4]), int(end[4:6]), int(end[6:]))
        return (e - s).days
    except ValueError:
        return None


def _infer_dechallenge(action, outcome_codes):
    """FAERS codes no dechallenge result, so infer one.

    Positive: the drug was stopped or reduced and at least one reaction was
    recovering/recovered. Negative: stopped or reduced and the reactions did
    not abate. Anything else is not assessable. This is a screening inference —
    the column name says so, and the package must too.
    """
    if action not in DECHALLENGE_ACTIONS:
        return ""
    verb = ACTIONDRUG[action].lower()
    if outcome_codes & OUTCOME_ABATED:
        return "Positive (inferred: %s, event abated)" % verb
    if outcome_codes & OUTCOME_NOT_ABATED:
        return "Negative (inferred: %s, event did not abate)" % verb
    return "Not assessable (%s, outcome unknown)" % verb


def extract(rec):
    """Flatten one openFDA record into the fields a narrative needs."""
    patient = rec.get("patient") or {}
    drugs = patient.get("drug") or []
    reactions = patient.get("reaction") or []

    mj_entries, mounjaro = _mounjaro_entries(drugs)
    others = [d for d in drugs if not any(d is x for x in mj_entries)]
    other_suspects = [d for d in others if d.get("drugcharacterization") == "1"]
    concomitants = [d for d in others if d.get("drugcharacterization") == "2"]

    # Suspect status has to be established here: openFDA cannot scope
    # drugcharacterization to the MOUNJARO entry at query time.
    mj_is_suspect = bool(mounjaro) and mounjaro.get("drugcharacterization") == "1"

    pts = [r.get("reactionmeddrapt", "") for r in reactions]
    outcome_codes = {r.get("reactionoutcome") for r in reactions}
    outcome_codes.discard(None)
    outcomes = {OUTCOME.get(c, "") for c in outcome_codes}
    outcomes.discard("")

    concomitant_names = [_drug_name(d) for d in concomitants if _drug_name(d)]
    # Secretagogue screening looks at every non-MOUNJARO drug, suspect or not:
    # a sulfonylurea confounds the hypoglycaemia read regardless of how the
    # reporter characterised it.
    other_blob = " | ".join(_drug_name(d) for d in others).lower()
    secretagogue = [k for k in SECRETAGOGUE_INSULIN if k in other_blob]

    all_products = " ".join(_product_blob(d) for d in drugs)
    excluded = [k for k in EXCLUDE_PRODUCT if k in all_products]

    crit = [label for field, label in SERIOUSNESS_FIELDS if rec.get(field) == "1"]
    fatal = "Death" in crit or "Fatal" in outcomes

    m = mounjaro or {}
    start, end = m.get("drugstartdate"), m.get("drugenddate")
    onset_proxy = _days_between(start, rec.get("receivedate"))

    # A report often carries several MOUNJARO entries — dose titration steps, or
    # separate exposure periods either side of a stop. Collapsing them to one
    # entry loses exactly what a causality narrative needs: a report coding a
    # treatment period, a gap, then a restart is documenting the rechallenge in
    # its drug array. Summarise the entries instead of dropping them.
    doses, periods = [], []
    for d in mj_entries:
        dt = (d.get("drugdosagetext") or "").strip()
        if dt and dt not in doses:
            doses.append(dt)
        s, e = d.get("drugstartdate"), d.get("drugenddate")
        if s or e:
            p = "%s..%s" % (s or "?", e or "ongoing/unknown")
            if p not in periods:
                periods.append(p)

    action = m.get("actiondrug", "")
    dechal = _infer_dechallenge(action, outcome_codes)
    rechal = m.get("drugrecurreadministration", "")

    unexpected_hits = [p for p in pts if p in UNEXPECTED_TERMS]
    hypo_hits = [p for p in pts if p in HYPO_TERMS]

    # Medication-error and product-use PTs are not adverse reactions and say
    # nothing about expectedness. Report them separately instead of letting them
    # inflate unlabeled_terms.
    admin_hits = [p for p in pts if p.lower() in labeled_terms.ADMINISTRATIVE_PT]
    unlabeled = [p for p in pts if p and p.lower() not in LABELED_PT
                 and p.lower() not in labeled_terms.ADMINISTRATIVE_PT]
    label_sections = sorted({labeled_terms.LABELED[p.lower()][0]
                             for p in pts if p.lower() in labeled_terms.LABELED})

    flags = []
    if not mj_is_suspect:
        flags.append("NOT-SUSPECT")
    if fatal:
        flags.append("FATAL")
    if unexpected_hits:
        flags.append("UNEXPECTED-TARGET")
    if hypo_hits and not secretagogue:
        flags.append("J2-CANDIDATE")
    if dechal.startswith("Positive"):
        flags.append("DECHALLENGE+")
    if rechal == "1":
        flags.append("RECHALLENGE+")
    if other_suspects:
        flags.append("MULTI-SUSPECT")
    if len(concomitant_names) >= 5:
        flags.append("CONFOUNDED")
    if not unlabeled:
        flags.append("ALL-LABELED")
    if admin_hits and not [p for p in pts if p.lower() not in labeled_terms.ADMINISTRATIVE_PT]:
        flags.append("ADMIN-ONLY")   # no adverse reaction reported at all
    if excluded:
        flags.append("EXCLUDE:" + ",".join(excluded))
    if not concomitant_names:
        flags.append("NO-CONMEDS")
    if start is None:
        flags.append("NO-START-DATE")

    return OrderedDict([
        ("safetyreportid", rec.get("safetyreportid", "")),
        ("version", rec.get("safetyreportversion", "")),
        ("flags", " ".join(flags)),
        ("mounjaro_is_suspect", "Y" if mj_is_suspect else "N"),
        ("reactions", "; ".join(pts)),
        ("unlabeled_terms", "; ".join(unlabeled)),
        ("administrative_terms", "; ".join(admin_hits)),
        ("label_sections", "; ".join(label_sections)),
        ("serious_criteria", "; ".join(crit)),
        ("outcome", "; ".join(sorted(outcomes))),
        ("receivedate", rec.get("receivedate", "")),
        ("receiptdate", rec.get("receiptdate", "")),
        ("report_type", REPORT_TYPE.get(rec.get("reporttype"), "")),
        ("reporter", QUALIFICATION.get(
            (rec.get("primarysource") or {}).get("qualification"), "")),
        ("country", rec.get("occurcountry", "")),
        ("age", patient.get("patientonsetage", "")),
        ("age_unit", AGE_UNIT.get(patient.get("patientonsetageunit"), "")),
        ("sex", SEX.get(patient.get("patientsex"), "")),
        ("suspect_product", _drug_name(m)),
        ("indication", m.get("drugindication", "")),
        ("dose_text", m.get("drugdosagetext", "")),
        ("route", m.get("drugadministrationroute", "")),
        ("therapy_start", start or ""),
        ("therapy_end", end or ""),
        ("therapy_duration", ("%s %s" % (m.get("drugtreatmentduration", ""),
                                         m.get("drugtreatmentdurationunit", ""))).strip()),
        ("onset_proxy_days", onset_proxy if onset_proxy is not None else ""),
        ("n_exposure_records", len(mj_entries)),
        ("dose_history", " | ".join(doses)),
        ("exposure_periods", " | ".join(periods)),
        ("action_with_drug", ACTIONDRUG.get(action, "")),
        ("dechallenge_inferred", dechal),
        ("rechallenge", RECHALLENGE.get(rechal, "")),
        ("n_concomitant", len(concomitant_names)),
        ("secretagogue_or_insulin", "; ".join(secretagogue)),
        ("concomitant_meds", "; ".join(concomitant_names[:25])),
        ("other_suspect_drugs", "; ".join(_drug_name(d) for d in other_suspects)),
    ])


# ---------------------------------------------------------------------------
# Modes
# ---------------------------------------------------------------------------

def run_counts():
    data = fetch(BASE, count="patient.reaction.reactionmeddrapt.exact")
    if not data:
        print("No results. Check the base filter and your network.")
        return
    print("NOTE: counts are over the raw base filter, before the suspect-drug")
    print("      check, so they include cases where MOUNJARO is concomitant.\n")
    print("%-55s %s" % ("REACTION (PT)", "CASES"))
    print("-" * 65)
    for row in data.get("results", [])[:60]:
        print("%-55s %d" % (row["term"][:55], row["count"]))


def score(r):
    """Sort key. Lower sorts first, so the most informative cases lead."""
    f = r["flags"]
    return -(("FATAL" in f) * 5 +
             ("UNEXPECTED-TARGET" in f) * 4 +
             ("J2-CANDIDATE" in f) * 4 +
             ("RECHALLENGE+" in f) * 3 +
             ("DECHALLENGE+" in f) * 2 +
             ("MULTI-SUSPECT" in f) * 1 -
             ("NO-START-DATE" in f) * 1)


def run_screen(only_group=None, keep_nonsuspect=False):
    os.makedirs(RAWDIR, exist_ok=True)
    seen, rows, by_id = {}, [], {}

    for gname, terms in GROUPS.items():
        if only_group and gname != only_group:
            continue
        print("\n=== group: %s (%d terms) ===" % (gname, len(terms)))
        for term in terms:
            recs = pull_term(term)
            new = 0
            for rec in recs:
                rid = rec.get("safetyreportid")
                if not rid:
                    continue
                if rid in seen:
                    # One case can hit several target terms. Record them all so
                    # the audit trail shows every reason it was pulled.
                    row = by_id[rid]
                    if term not in row["matched_terms"].split("; "):
                        row["matched_terms"] += "; " + term
                    if gname not in row["screen_groups"].split("; "):
                        row["screen_groups"] += "; " + gname
                    continue
                seen[rid] = rec
                row = extract(rec)
                row["screen_groups"] = gname
                row["matched_terms"] = term
                rows.append(row)
                by_id[rid] = row
                new += 1
            if recs:
                print("  %-50s %3d hits, %3d new" % (term[:50], len(recs), new))
            time.sleep(SLEEP)

    if not rows:
        print("\nNo candidates found.")
        return

    kept = [r for r in rows if "EXCLUDE:" not in r["flags"]]
    dropped_product = len(rows) - len(kept)

    dropped_nonsuspect = 0
    if not keep_nonsuspect:
        before = len(kept)
        kept = [r for r in kept if r["mounjaro_is_suspect"] == "Y"]
        dropped_nonsuspect = before - len(kept)

    if not kept:
        print("\n%d unique cases, all removed by the exclusion filters. "
              "Nothing to write." % len(rows))
        return

    kept.sort(key=score)

    for r in kept:
        rid = r["safetyreportid"]
        with open(os.path.join(RAWDIR, "%s.json" % rid), "w") as fh:
            json.dump(seen[rid], fh, indent=2)

    path = os.path.join(OUTDIR, "candidates.csv")
    cols = list(kept[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(kept)

    print("\n%d unique cases" % len(rows))
    print("  -%d excluded (Zepbound/compounded)" % dropped_product)
    print("  -%d excluded (MOUNJARO not a suspect drug)" % dropped_nonsuspect)
    print("  =%d written" % len(kept))
    print("  -> %s" % path)
    print("  -> %s/<id>.json" % RAWDIR)

    print("\nTarget mix coverage:")
    for label, test in [
        ("fatal / death criterion", lambda f: "FATAL" in f),
        ("unexpected (Part 6 target)", lambda f: "UNEXPECTED-TARGET" in f),
        ("J2 hypoglycaemia, no secretagogue", lambda f: "J2-CANDIDATE" in f),
        ("serious but all-labeled", lambda f: "ALL-LABELED" in f),
        ("positive dechallenge (inferred)", lambda f: "DECHALLENGE+" in f),
        ("positive rechallenge (coded)", lambda f: "RECHALLENGE+" in f),
        ("confounded / multi-suspect",
         lambda f: "CONFOUNDED" in f or "MULTI-SUSPECT" in f),
    ]:
        n = sum(1 for r in kept if test(r["flags"]))
        print("  %-38s %d" % (label, n))


def run_dump(report_id):
    data = fetch('safetyreportid:"%s"' % report_id, limit=1)
    if not data or not data.get("results"):
        print("Not found: %s" % report_id)
        return
    print(json.dumps(data["results"][0], indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--counts", action="store_true",
                    help="print reaction tallies for the base filter and exit")
    ap.add_argument("--group", choices=list(GROUPS.keys()),
                    help="run only one screening group")
    ap.add_argument("--dump", metavar="REPORT_ID",
                    help="print the full JSON record for one safetyreportid")
    ap.add_argument("--keep-nonsuspect", action="store_true",
                    help="keep cases where MOUNJARO is only a concomitant "
                         "(flagged NOT-SUSPECT); off by default")
    ap.add_argument("--variants", action="store_true",
                    help="treat labeled_terms.PROPOSED_VARIANTS as labeled "
                         "(unreviewed judgment calls; off by default)")
    args = ap.parse_args()

    global LABELED_PT, INCLUDE_VARIANTS
    if args.variants:
        INCLUDE_VARIANTS = True
        LABELED_PT = labeled_terms.labeled_pt(include_variants=True)
        sys.stderr.write(
            "Using %d labeled terms INCLUDING %d proposed granularity variants. "
            "Those are unreviewed — confirm against the USPI before publishing.\n\n"
            % (len(LABELED_PT), len(labeled_terms.PROPOSED_VARIANTS)))

    if not API_KEY:
        sys.stderr.write(
            "Note: no OPENFDA_API_KEY set. The anonymous rate limit is low; "
            "a free key from open.fda.gov/apis/authentication will avoid 429s.\n\n")

    if args.dump:
        run_dump(args.dump)
    elif args.counts:
        run_counts()
    else:
        run_screen(args.group, keep_nonsuspect=args.keep_nonsuspect)


if __name__ == "__main__":
    main()
