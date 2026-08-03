"""Checks on the USPI-derived term set.

The point of labeled_terms.py is traceability: an expectedness call has to lead
back to a label section, not to someone's memory. These tests enforce that the
structure stays intact — they cannot verify that a quote is faithful to the PDF,
which is a human review job.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import faers_screen as fs
import labeled_terms as lt

TIERS = {"BOXED", "CONTRA", "WARNING", "TRIAL", "POSTMARKETING"}
failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


# every labeled term is traceable
for term, entry in lt.LABELED.items():
    check(term == term.lower(), "term not lowercased: %r" % term)
    check(isinstance(entry, tuple) and len(entry) == 3, "%s: bad entry shape" % term)
    section, tier, quote = entry
    check(bool(section.strip()), "%s: empty section" % term)
    check(tier in TIERS, "%s: unknown tier %r" % (term, tier))
    check(len(quote.strip()) >= 10, "%s: quote too short to be evidence: %r" % (term, quote))

# proposed variants stay proposed
for term, entry in lt.PROPOSED_VARIANTS.items():
    check(term == term.lower(), "variant not lowercased: %r" % term)
    check(len(entry) == 4, "%s: variant needs (concept, section, rationale, cases)" % term)
    check(term not in lt.LABELED,
          "%s is in both LABELED and PROPOSED_VARIANTS — decide which" % term)
    check(term not in lt.REJECTED_VARIANTS,
          "%s is both proposed and rejected — decide which" % term)
    # a variant whose target is not labeled cannot label anything
    target = entry[0].split(" / ")[0].split(" (")[0].strip().lower()
    check(target in lt.LABELED or entry[3] == 0,
          "%s maps to %r, which is not labeled — it is moot, not proposed"
          % (term, target))

# rejected variants stay rejected and out of the labeled set
for term, entry in lt.REJECTED_VARIANTS.items():
    check(term not in lt.LABELED, "%s was rejected but is in LABELED" % term)
    check(term not in lt.labeled_pt(include_variants=True),
          "%s was rejected but --variants would still label it" % term)
    check(len(entry) == 3 and len(entry[2].strip()) >= 20,
          "%s: rejection needs (date, reason, rationale)" % term)

# the gastroparesis family is one clinical entity: none labeled, all screened
for t in ("gastroparesis", "impaired gastric emptying", "gastrointestinal hypomotility"):
    check(t not in lt.labeled_pt(include_variants=True), "%s must not be labeled" % t)
for t in ("Gastroparesis", "Impaired gastric emptying", "Gastrointestinal hypomotility"):
    check(any(t in g for g in fs.GROUPS.values()),
          "%s is not screened — reporters use it instead of 'Gastroparesis'" % t)

# the two sets must not collide
overlap = set(lt.LABELED) & lt.ADMINISTRATIVE_PT
check(not overlap, "terms both labeled and administrative: %s" % sorted(overlap))

# variants are off unless asked for
check(lt.labeled_pt() == set(lt.LABELED), "labeled_pt() leaked proposed variants")
check(lt.labeled_pt(include_variants=True) ==
      set(lt.LABELED) | set(lt.PROPOSED_VARIANTS), "include_variants did not add them")
check(fs.INCLUDE_VARIANTS is False, "faers_screen defaults to including variants")
check(fs.LABELED_PT == set(lt.LABELED), "faers_screen is not using the label-derived set")

# a labeled term must never also be screened as unexpected
both = [t for t in fs.UNEXPECTED_TERMS if t.lower() in fs.LABELED_PT]
check(not both, "terms in UNEXPECTED_TERMS that the label lists: %s" % both)

# decisions: labeled means observed in humans TAKING MOUNJARO
for bucket, why in ((lt.NONCLINICAL_ONLY, "nonclinical"),
                    (lt.CLASS_OR_MECHANISM_ONLY, "class/mechanism only")):
    for term, entry in bucket.items():
        check(term not in lt.LABELED, "%s is %s and must not be labeled" % (term, why))
        check(term not in lt.labeled_pt(include_variants=True),
              "%s leaked into the labeled set via variants" % term)
        check(len(entry) == 3 and len(entry[2].strip()) >= 20,
              "%s: needs (section, reason, supporting quote)" % term)
check("thyroid c-cell tumour" in lt.NONCLINICAL_ONLY,
      "the rodent C-cell finding must stay recorded as nonclinical")
for t in ("cholecystitis", "aspiration", "gastroparesis", "diabetic retinopathy"):
    check(t in lt.CLASS_OR_MECHANISM_ONLY, "%s must stay recorded as class/mechanism only" % t)
# 5.8 attributes these three to MOUNJARO-treated patients, so they stay labeled
for t in ("cholelithiasis", "biliary colic", "cholecystectomy"):
    check(t in lt.LABELED, "%s is MOUNJARO-observed in 5.8 and must stay labeled" % t)
thyroid = [t for t in fs.UNEXPECTED_TERMS if "thyroid" in t.lower()]
check(len(thyroid) >= 8, "thyroid malignancy PTs missing from UNEXPECTED_TERMS: %s" % thyroid)
check("Medullary thyroid cancer" in fs.UNEXPECTED_TERMS,
      "the real MedDRA PT is 'Medullary thyroid cancer', not '...carcinoma'")
check("Medullary thyroid carcinoma" not in fs.UNEXPECTED_TERMS,
      "'Medullary thyroid carcinoma' is not a MedDRA PT and matches 0 cases")
check(len(lt.DECIDED) > 0, "DECIDED emptied — decisions must stay on the record")

# administrative PTs must not reach unlabeled_terms
rec = {"safetyreportid": "1", "occurcountry": "US",
       "patient": {"reaction": [{"reactionmeddrapt": "Off label use"},
                                {"reactionmeddrapt": "Nausea"},
                                {"reactionmeddrapt": "Blindness"}],
                   "drug": [{"medicinalproduct": "MOUNJARO",
                             "drugcharacterization": "1"}]}}
row = fs.extract(rec)
check(row["administrative_terms"] == "Off label use", row["administrative_terms"])
check(row["unlabeled_terms"] == "Blindness",
      "administrative PT leaked into unlabeled_terms: %r" % row["unlabeled_terms"])
check(row["label_sections"] == "6.1", row["label_sections"])

# a case reporting nothing but administrative PTs is not "all labeled" in any
# meaningful sense — it reports no adverse reaction at all
rec2 = {"safetyreportid": "2", "occurcountry": "US",
        "patient": {"reaction": [{"reactionmeddrapt": "Off label use"}],
                    "drug": [{"medicinalproduct": "MOUNJARO",
                              "drugcharacterization": "1"}]}}
check("ADMIN-ONLY" in fs.extract(rec2)["flags"], fs.extract(rec2)["flags"])

# An expectedness question may only leave OPEN_QUESTIONS by being decided, and
# every variant must end up somewhere. Nothing is allowed to just disappear.
for term in ("blood glucose decreased", "abdominal pain upper", "abdominal pain lower",
             "small intestinal obstruction", "large intestinal obstruction", "subileus",
             "renal impairment", "renal failure acute"):
    check(term in lt.LABELED, "accepted variant %s is not in LABELED" % term)
check("pancreatitis chronic" in lt.REJECTED_VARIANTS,
      "pancreatitis chronic was rejected and must stay on the record")
check(not lt.PROPOSED_VARIANTS or lt.OPEN_QUESTIONS,
      "variants are still proposed but no open question tracks them")
check(len(lt.DECIDED) >= 3, "decision record lost entries")

print("labeled terms: %d   proposed variants: %d   administrative PTs: %d   open questions: %d"
      % (len(lt.LABELED), len(lt.PROPOSED_VARIANTS), len(lt.ADMINISTRATIVE_PT),
         len(lt.OPEN_QUESTIONS)))
by_tier = {}
for _, (sec, tier, _q) in lt.LABELED.items():
    by_tier[tier] = by_tier.get(tier, 0) + 1
print("by evidence tier:", dict(sorted(by_tier.items())))

if failures:
    print("\n%d CHECK(S) FAILED" % len(failures))
    for f in failures:
        print("  - %s" % f)
    sys.exit(1)
print("ALL CHECKS PASSED")
