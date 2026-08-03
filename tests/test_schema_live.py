"""Live schema check: every openFDA field the extractor reads must exist.

This is the test that would have caught the drugdechal/drugrechal bug. Those
field names were never in openFDA, so the columns were empty in 100% of rows
and the dechallenge/rechallenge flags never fired — but the offline fixtures
declared the fields themselves, so nothing failed.

Requires network. Run it after changing any field name in faers_screen.py:

    python tests/test_schema_live.py
"""
import collections
import time
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import faers_screen as fs

SAMPLE = 100

# Fields faers_screen.py reads, by level. A field is considered real if it
# appears at least once across the sample; most are sparsely populated, so
# "never present in 100 serious US MOUNJARO cases" means the name is wrong.
REPORT_FIELDS = [
    "safetyreportid", "safetyreportversion", "receivedate", "receiptdate",
    "reporttype", "occurcountry", "serious", "primarysource",
    "seriousnessdeath", "seriousnesshospitalization", "seriousnessother",
]
PATIENT_FIELDS = ["patientonsetage", "patientonsetageunit", "patientsex",
                  "reaction", "drug"]
DRUG_FIELDS = [
    "medicinalproduct", "drugcharacterization", "drugindication",
    "drugdosagetext", "drugadministrationroute", "drugstartdate",
    "drugenddate", "drugtreatmentduration", "drugtreatmentdurationunit",
    "actiondrug", "drugrecurreadministration", "activesubstance", "openfda",
]
REACTION_FIELDS = ["reactionmeddrapt", "reactionoutcome"]

# Names that look plausible but do not exist. Guards against reintroducing them.
KNOWN_ABSENT = ["drugdechal", "drugrechal", "drugdechallenge", "drugrechallenge"]


def main():
    print("pulling %d live records under the base filter..." % SAMPLE)
    data = fs.fetch(fs.BASE, limit=SAMPLE)
    if not data or not data.get("results"):
        print("FAILED: no records returned. Network down, or the base filter "
              "matches nothing (which is itself a failure).")
        return 1
    recs = data["results"]
    print("got %d\n" % len(recs))

    report = collections.Counter()
    patient = collections.Counter()
    drug = collections.Counter()
    reaction = collections.Counter()
    for r in recs:
        report.update(r.keys())
        p = r.get("patient") or {}
        patient.update(p.keys())
        for d in p.get("drug") or []:
            drug.update(d.keys())
        for x in p.get("reaction") or []:
            reaction.update(x.keys())

    missing = []
    for label, expected, seen in [
        ("report", REPORT_FIELDS, report),
        ("patient", PATIENT_FIELDS, patient),
        ("drug", DRUG_FIELDS, drug),
        ("reaction", REACTION_FIELDS, reaction),
    ]:
        print("%s-level fields:" % label)
        for f in expected:
            n = seen.get(f, 0)
            print("  %-34s %s" % (f, n if n else "ABSENT  <-- not a real field"))
            if not n:
                missing.append("%s.%s" % (label, f))
        print()

    resurrected = [f for f in KNOWN_ABSENT if drug.get(f)]

    # The suspect-scoping problem is a property of the API, not of our code.
    # If openFDA ever nests the drug array this assertion flips, and the
    # post-pull filter can be simplified.
    nonsuspect = 0
    for r in recs:
        entries, primary = fs._mounjaro_entries((r.get("patient") or {}).get("drug") or [])
        if not primary or primary.get("drugcharacterization") != "1":
            nonsuspect += 1
    print("cases where MOUNJARO is not the suspect drug: %d / %d "
          "(query cannot scope drugcharacterization; post-pull filter handles it)\n"
          % (nonsuspect, len(recs)))

    # Every screening term must be a real MedDRA PT. "Medullary thyroid
    # carcinoma" sat in UNEXPECTED_TERMS returning 0 cases while the real PT,
    # "Medullary thyroid cancer", went unscreened — a dead term is invisible
    # because zero hits looks exactly like a rare event.
    # Zero cases under the MOUNJARO filter proves nothing — the term may just be
    # rare for this drug. Query FAERS-wide to tell the two apart: a term with no
    # hits anywhere is not a MedDRA PT.
    print("checking every screening term is a real MedDRA PT...")
    dead, rare = [], []
    for group, terms in fs.GROUPS.items():
        for term in terms:
            q = 'patient.reaction.reactionmeddrapt:"%s"' % term.replace(" ", "+")
            d = fs.fetch(q, limit=1)
            n_all = d.get("meta", {}).get("results", {}).get("total", 0) if d else 0
            time.sleep(0.2)
            if n_all == 0:
                dead.append("%s (%s)" % (term, group))
                continue
            d = fs.fetch(fs.BASE + "+AND+" + q, limit=1)
            n_mj = d.get("meta", {}).get("results", {}).get("total", 0) if d else 0
            if n_mj == 0:
                rare.append("%s (%s, %d FAERS-wide)" % (term, group, n_all))
            time.sleep(0.2)
    total_terms = sum(len(t) for t in fs.GROUPS.values())
    print("  %d dead, %d real but zero for MOUNJARO, %d matching, of %d\n"
          % (len(dead), len(rare), total_terms - len(dead) - len(rare), total_terms))
    if rare:
        print("  real PTs with no MOUNJARO cases (expected for rare events):")
        for t in rare:
            print("    - %s" % t)
        print()

    if missing:
        print("FAILED: %d field name(s) do not exist in openFDA:" % len(missing))
        for f in missing:
            print("  - %s" % f)
        return 1
    if dead:
        print("FAILED: %d screening term(s) match nothing — check they are real "
              "MedDRA PTs and not synonyms:" % len(dead))
        for t in dead:
            print("  - %s" % t)
        return 1
    if resurrected:
        print("FAILED: known-absent field(s) back in the data model: %s" % resurrected)
        return 1
    print("ALL FIELD NAMES VERIFIED AGAINST LIVE DATA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
