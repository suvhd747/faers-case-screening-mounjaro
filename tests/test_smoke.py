"""Offline smoke test: feeds synthetic openFDA records through the pipeline.

Fixture field names are checked against live openFDA data by
tests/test_schema_live.py. Run that after editing fixtures — an earlier
version of this file invented drugdechal/drugrechal, which do not exist in
openFDA, so the suite happily asserted that a broken extractor was correct.
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import faers_screen as fs

# MOUNJARO suspect, drug withdrawn, events resolved -> inferred positive
# dechallenge. Metformin must not read as a secretagogue.
REC_J2 = {
    "safetyreportid": "10000001", "safetyreportversion": "2",
    "receivedate": "20250310", "receiptdate": "20250402", "reporttype": "1",
    "occurcountry": "US", "serious": "1", "seriousnesshospitalization": "1",
    "primarysource": {"qualification": "1"},
    "patient": {
        "patientonsetage": "58", "patientonsetageunit": "801", "patientsex": "2",
        "reaction": [{"reactionmeddrapt": "Hypoglycaemic coma", "reactionoutcome": "1"},
                     {"reactionmeddrapt": "Hypoglycaemia", "reactionoutcome": "1"}],
        "drug": [
            {"medicinalproduct": "MOUNJARO", "drugcharacterization": "1",
             "drugindication": "Type 2 diabetes mellitus", "drugdosagetext": "10 MG, WEEKLY",
             "drugadministrationroute": "058", "drugstartdate": "20241101",
             "drugenddate": "20250228", "actiondrug": "1",
             "drugrecurreadministration": "3",
             "openfda": {"brand_name": ["MOUNJARO"]}},
            {"medicinalproduct": "METFORMIN HYDROCHLORIDE", "drugcharacterization": "2"},
            {"medicinalproduct": "LISINOPRIL", "drugcharacterization": "2"},
        ],
    },
}

# Fatal, unexpected PT, second suspect drug, insulin on board.
REC_UNEXP = {
    "safetyreportid": "10000002", "safetyreportversion": "1",
    "receivedate": "20240715", "receiptdate": "20240715", "reporttype": "1",
    "occurcountry": "US", "serious": "1", "seriousnessdeath": "1",
    "primarysource": {"qualification": "3"},
    "patient": {
        "patientonsetage": "64", "patientonsetageunit": "801", "patientsex": "1",
        "reaction": [{"reactionmeddrapt": "Drug-induced liver injury", "reactionoutcome": "5"}],
        "drug": [
            {"activesubstance": {"activesubstancename": "TIRZEPATIDE"},
             "drugcharacterization": "1", "actiondrug": "1",
             "openfda": {"brand_name": ["MOUNJARO"]}},
            {"medicinalproduct": "ATORVASTATIN", "drugcharacterization": "1"},
            {"medicinalproduct": "INSULIN GLARGINE", "drugcharacterization": "2"},
            {"medicinalproduct": "AMLODIPINE", "drugcharacterization": "2"},
            {"medicinalproduct": "ASPIRIN", "drugcharacterization": "2"},
            {"medicinalproduct": "OMEPRAZOLE", "drugcharacterization": "2"},
            {"medicinalproduct": "SERTRALINE", "drugcharacterization": "2"},
        ],
    },
}

# All-labeled event, coded positive rechallenge.
REC_EXPECTED = {
    "safetyreportid": "10000003", "safetyreportversion": "1",
    "receivedate": "20230920", "receiptdate": "20230920", "reporttype": "1",
    "occurcountry": "US", "serious": "1", "seriousnesshospitalization": "1",
    "primarysource": {"qualification": "5"},
    "patient": {
        "reaction": [{"reactionmeddrapt": "Pancreatitis acute", "reactionoutcome": "2"}],
        "drug": [{"medicinalproduct": "MOUNJARO", "drugcharacterization": "1",
                  "drugstartdate": "20230801", "actiondrug": "1",
                  "drugrecurreadministration": "1",
                  "openfda": {"brand_name": ["MOUNJARO"]}}],
    },
}

# Different product — must never enter a MOUNJARO case series.
REC_ZEPBOUND = {
    "safetyreportid": "10000004", "safetyreportversion": "1",
    "receivedate": "20250101", "occurcountry": "US", "serious": "1",
    "patient": {
        "reaction": [{"reactionmeddrapt": "Rhabdomyolysis"}],
        "drug": [{"medicinalproduct": "ZEPBOUND", "drugcharacterization": "1",
                  "openfda": {"brand_name": ["ZEPBOUND"],
                              "generic_name": ["TIRZEPATIDE"]}}],
    },
}

# MOUNJARO present but concomitant; the suspect is something else entirely.
# The base query matches this case because drugcharacterization:1 is satisfied
# by the other drug — openFDA cannot scope the two clauses to one drug entry.
REC_NONSUSPECT = {
    "safetyreportid": "10000005", "safetyreportversion": "1",
    "receivedate": "20250201", "occurcountry": "US", "serious": "1",
    "seriousnesshospitalization": "1",
    "patient": {
        "reaction": [{"reactionmeddrapt": "Thrombocytopenia", "reactionoutcome": "3"}],
        "drug": [
            {"medicinalproduct": "HEPARIN SODIUM", "drugcharacterization": "1",
             "actiondrug": "1"},
            {"medicinalproduct": "MOUNJARO", "drugcharacterization": "2",
             "openfda": {"brand_name": ["MOUNJARO"]}},
        ],
    },
}

# Listed twice: concomitant first, suspect second. The suspect entry must win.
REC_DUPLICATE_ENTRY = {
    "safetyreportid": "10000006", "safetyreportversion": "1",
    "receivedate": "20250401", "occurcountry": "US", "serious": "1",
    "seriousnessother": "1",
    "patient": {
        "reaction": [{"reactionmeddrapt": "Hepatic failure", "reactionoutcome": "3"}],
        "drug": [
            {"medicinalproduct": "MOUNJARO", "drugcharacterization": "2"},
            {"medicinalproduct": "MOUNJARO", "drugcharacterization": "1",
             "drugstartdate": "20250101", "actiondrug": "2",
             "openfda": {"brand_name": ["MOUNJARO"]}},
        ],
    },
}

BY_TERM = {
    "Hypoglycaemic coma": [REC_J2],
    "Hypoglycaemia": [REC_J2],
    "Drug-induced liver injury": [REC_UNEXP],
    "Pancreatitis acute": [REC_EXPECTED],
    "Rhabdomyolysis": [REC_ZEPBOUND],
    "Thrombocytopenia": [REC_NONSUSPECT],
    "Hepatic failure": [REC_DUPLICATE_ENTRY],
    # same case reachable from two target terms -> matched_terms must collect both
    "Liver injury": [REC_UNEXP],
}


def fake_pull_term(term):
    return BY_TERM.get(term, [])


fs.pull_term = fake_pull_term
fs.SLEEP = 0

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


print("--- extract() on the J2 record ---")
row = fs.extract(REC_J2)
for k, v in row.items():
    print("  %-26s %s" % (k, v))

check("J2-CANDIDATE" in row["flags"], "J2 flag missing")
check("DECHALLENGE+" in row["flags"], "inferred dechallenge flag missing")
check("NOT-SUSPECT" not in row["flags"], "suspect MOUNJARO wrongly flagged NOT-SUSPECT")
check(row["mounjaro_is_suspect"] == "Y", "mounjaro_is_suspect should be Y")
check(row["onset_proxy_days"] == 129, "onset proxy: %s" % row["onset_proxy_days"])
check(row["secretagogue_or_insulin"] == "", "metformin misread as secretagogue")
check(row["action_with_drug"] == "Drug withdrawn", row["action_with_drug"])
check(row["dechallenge_inferred"].startswith("Positive"), row["dechallenge_inferred"])
check(row["rechallenge"] == "Unknown", row["rechallenge"])
check(row["n_concomitant"] == 2, "n_concomitant: %s" % row["n_concomitant"])

row2 = fs.extract(REC_UNEXP)
check("UNEXPECTED-TARGET" in row2["flags"], row2["flags"])
check("FATAL" in row2["flags"], "fatal case not flagged: %s" % row2["flags"])
check("MULTI-SUSPECT" in row2["flags"], row2["flags"])
check("CONFOUNDED" in row2["flags"], row2["flags"])
check("DECHALLENGE+" not in row2["flags"],
      "withdrawn + fatal must not read as positive dechallenge: %s" % row2["flags"])
check(row2["dechallenge_inferred"].startswith("Negative"), row2["dechallenge_inferred"])
check("glargine" in row2["secretagogue_or_insulin"], row2["secretagogue_or_insulin"])
check(row2["serious_criteria"] == "Death", row2["serious_criteria"])
# ATORVASTATIN is a co-suspect, not a concomitant
check(row2["n_concomitant"] == 5, "n_concomitant: %s" % row2["n_concomitant"])
check(row2["other_suspect_drugs"] == "ATORVASTATIN", row2["other_suspect_drugs"])

row3 = fs.extract(REC_EXPECTED)
check("ALL-LABELED" in row3["flags"], row3["flags"])
check("RECHALLENGE+" in row3["flags"], "coded rechallenge missed: %s" % row3["flags"])
check(row3["rechallenge"] == "Positive (reaction recurred)", row3["rechallenge"])
check("NO-CONMEDS" in row3["flags"], row3["flags"])

row4 = fs.extract(REC_ZEPBOUND)
check("EXCLUDE:zepbound" in row4["flags"], row4["flags"])

row5 = fs.extract(REC_NONSUSPECT)
check("NOT-SUSPECT" in row5["flags"], "concomitant MOUNJARO not flagged: %s" % row5["flags"])
check(row5["mounjaro_is_suspect"] == "N", row5["mounjaro_is_suspect"])
check(row5["other_suspect_drugs"] == "HEPARIN SODIUM", row5["other_suspect_drugs"])

row6 = fs.extract(REC_DUPLICATE_ENTRY)
check(row6["mounjaro_is_suspect"] == "Y",
      "suspect entry lost to a duplicate concomitant entry: %s" % row6["flags"])
check(row6["therapy_start"] == "20250101", row6["therapy_start"])
check(row6["action_with_drug"] == "Dose reduced", row6["action_with_drug"])
check(row6["n_concomitant"] == 0,
      "duplicate MOUNJARO entry counted as a conmed: %s" % row6["n_concomitant"])

# ranking: a fatal unexpected case must outrank an all-labeled one
check(fs.score(row2) < fs.score(row3), "fatal unexpected case does not rank first")

print("\n--- run_screen() end to end ---")
tmp = tempfile.mkdtemp(prefix="faers-smoke-")
fs.OUTDIR = tmp
fs.RAWDIR = os.path.join(tmp, "raw")
try:
    fs.run_screen()

    with open(os.path.join(tmp, "candidates.csv")) as fh:
        body = fh.read()
    print("\n--- candidates.csv ---")
    print(body)

    check("10000004" not in body, "Zepbound case was not excluded")
    check("10000005" not in body, "non-suspect MOUNJARO case was not excluded")
    for rid in ("10000001", "10000002", "10000003", "10000006"):
        check(rid in body, "%s missing from CSV" % rid)
    check("Drug-induced liver injury; Liver injury" in body
          or "Liver injury" in body.split("10000002")[1].split("\n")[0],
          "matched_terms did not accumulate the second hit")
    check(sorted(os.listdir(os.path.join(tmp, "raw"))) ==
          ["10000001.json", "10000002.json", "10000003.json", "10000006.json"],
          "raw/ contents do not match the CSV")

    # every case excluded -> must not crash on kept[0]
    fs.pull_term = lambda term: [REC_ZEPBOUND] if term == "Rhabdomyolysis" else []
    fs.run_screen(only_group="unexpected")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

if failures:
    print("\n%d CHECK(S) FAILED" % len(failures))
    for f in failures:
        print("  - %s" % f)
    sys.exit(1)
print("ALL CHECKS PASSED")
