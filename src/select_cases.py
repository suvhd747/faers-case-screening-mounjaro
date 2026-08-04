#!/usr/bin/env python3
"""Pick one case per slot for the safety narrative package.

Target mix (five distinct cases):
    1 expected      serious and fully labeled
    2 unexpected    unlabeled target reaction, minimal confounding
    3 j2            hypoglycaemia with no secretagogue or insulin on board;
                    a SEVERE hypoglycaemia PT is the strongest version
    4 confounded    causality genuinely unattributable
    5 challenge     dechallenge and/or rechallenge information

Slots are filled scarcest-first, because supply is wildly uneven: severe
hypoglycaemia without a secretagogue and coded positive rechallenge each have
single-digit candidate pools, while the expected and confounded slots have
hundreds. Filling a plentiful slot first can strand a scarce one.

Within a slot, candidates are ranked by narrative usability — a case is only
worth writing up if the coded record actually supports a paragraph.

Slots may be pinned to a specific case where a reviewer's judgement beats the
scoring — see PINNED. Pins are honoured regardless of rank, validated against
the screened set, and recorded in the output with their reason.

Usage
    python src/select_cases.py                  # recommended case per slot
    python src/select_cases.py --depth 5        # show 5 alternates per slot
    python src/select_cases.py --pin j2=1234567 # force one slot (repeatable)
    python src/select_cases.py --no-pins        # ignore PINNED, select automatically
    python src/select_cases.py --out X          # write the picks somewhere else

Writes output/selected_cases.csv: one row per slot, carrying every column from
candidates.csv plus the slot name, the rank shown, and the completeness score,
so the package can be handed on without the reader re-deriving the selection.
"""

import argparse
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "output", "candidates.csv")
RAW = os.path.join(ROOT, "output", "raw")
OUT = os.path.join(ROOT, "output", "selected_cases.csv")

SEVERE_HYPO = {"Hypoglycaemic coma", "Hypoglycaemic seizure",
               "Hypoglycaemic unconsciousness"}

# Fields a narrative paragraph needs. Weighted: you can write around a missing
# dose, not around a missing outcome.
NARRATIVE_FIELDS = [
    ("age", 2), ("sex", 2), ("indication", 2), ("dose_text", 2),
    ("therapy_start", 3), ("onset_proxy_days", 2), ("outcome", 3),
    ("serious_criteria", 3), ("reporter", 1), ("route", 1),
    ("action_with_drug", 2), ("therapy_end", 1),
]


def flags(r):
    return set(r["flags"].split())


def pts(r):
    return {p.strip() for p in r["reactions"].split("; ") if p.strip()}


def completeness(r):
    return sum(w for f, w in NARRATIVE_FIELDS if r.get(f, "").strip())


MAX_COMPLETENESS = sum(w for _, w in NARRATIVE_FIELDS)


def hcp_reported(r):
    """Physician/pharmacist reports carry more clinical detail than consumer ones."""
    return r["reporter"] in ("Physician", "Pharmacist", "Other health professional")


# A case below this cannot carry a narrative paragraph, whatever its flags say.
# Applied as a gate rather than a score term, because flag bonuses otherwise
# promote unwritable cases: a severe-hypoglycaemia case with no age, no sex and
# no start date beat a 95%-complete one purely on a dechallenge bonus.
MIN_COMPLETENESS_PCT = 70


def writable(r):
    return 100 * completeness(r) // MAX_COMPLETENESS >= MIN_COMPLETENESS_PCT


# Malignancies have unknowable latency from spontaneous report data — there is
# no way to argue attribution from a coded record, so they make poor "clean"
# narratives even when the PT is genuinely unlabeled.
NEOPLASM_HINTS = ("carcinoma", "cancer", "neoplasm", "tumour", "tumor", "lymphoma")


def is_neoplasm(r):
    return any(k in r["reactions"].lower() for k in NEOPLASM_HINTS)


# ---------------------------------------------------------------------------
# Slots, scarcest first. eligible() gates, score() ranks within the gate.
# ---------------------------------------------------------------------------

def _j2_eligible(r):
    return "J2-CANDIDATE" in flags(r) and not r["secretagogue_or_insulin"].strip()


def _j2_score(r):
    """Severe hypoglycaemia dominates, but note what "no secretagogue" rests on.

    The J2 flag fires when hypoglycaemia is reported and no secretagogue or
    insulin is detected among the other drugs. Where a case lists concomitants
    and none of them is a secretagogue, that is positive evidence. Where a case
    lists no concomitants at all, it is only silence — and 122 of 147 J2 cases
    are silent. The conmed-evidence bonus surfaces that difference; it does not
    outweigh a severe PT, because in this dataset no case has both.
    """
    # No separate bonus for the plain "Hypoglycaemia" PT: it double-counts with
    # the focus term below and perversely outscored the severe PTs, which are
    # what this slot is for.
    s = 60 if pts(r) & SEVERE_HYPO else 0
    # A case whose headline event is an unlabeled target belongs in the
    # unexpected slot — there the hypoglycaemia is a footnote, not the story.
    s -= 25 if "UNEXPECTED-TARGET" in flags(r) else 0
    n_conc = int(r["n_concomitant"] or 0)
    s += 18 if n_conc >= 3 else (8 if n_conc >= 1 else 0)
    # hypoglycaemia should be the case, not a footnote in a longer PT list
    p = [x.strip() for x in r["reactions"].split("; ") if x.strip()]
    hypo = [x for x in p if "hypogly" in x.lower() or "glucose decreased" in x.lower()]
    s += int(30 * len(hypo) / max(1, len(p)))
    s += 15 if "DECHALLENGE+" in flags(r) else 0
    s -= 15 if "MULTI-SUSPECT" in flags(r) else 0
    return s + completeness(r) + (5 if hcp_reported(r) else 0)


def _challenge_score(r):
    f = flags(r)
    s = 60 if "RECHALLENGE+" in f else 0          # coded, rare, strongest
    s += 25 if "DECHALLENGE+" in f else 0
    s -= 10 if "MULTI-SUSPECT" in f else 0        # a clean challenge is worth more
    return s + completeness(r) + (5 if hcp_reported(r) else 0)


def _unexpected_score(r):
    """"Cleanly" is the brief: attribution should be arguable from the record.

    That favours a single acute unlabeled event with a positive dechallenge and
    few concomitants — not the most dramatic case. Severity is deliberately
    weighted low; a fatal outcome makes a case compelling, not clean.
    """
    f = flags(r)
    s = 0
    s -= 40 if "MULTI-SUSPECT" in f else 0
    s -= 30 if "CONFOUNDED" in f else 0
    s -= 35 if is_neoplasm(r) else 0             # latency unknowable
    s += 25 if "DECHALLENGE+" in f else 0
    s += 10 if "RECHALLENGE+" in f else 0
    s += 5 if "FATAL" in f else 0
    n_unlabeled = len([p for p in r["unlabeled_terms"].split("; ") if p.strip()])
    s += max(0, 18 - 6 * (n_unlabeled - 1))      # one clear event reads cleanest
    s += max(0, 15 - 3 * int(r["n_concomitant"] or 0))
    return s + 2 * completeness(r) + (8 if hcp_reported(r) else 0)


def _confounded_score(r):
    f = flags(r)
    s = 30 if "MULTI-SUSPECT" in f else 0
    s += 25 if "CONFOUNDED" in f else 0
    s += min(20, 2 * int(r["n_concomitant"] or 0))
    s += 10 if r["secretagogue_or_insulin"].strip() else 0
    s += 10 if r["other_suspect_drugs"].strip() else 0
    return s + completeness(r) + (5 if hcp_reported(r) else 0)


def _expected_score(r):
    """A clean demonstration that the screen recognises a labeled event.

    Confounding is the *other* slot's job, so penalise it here — otherwise the
    two narratives make the same point twice.
    """
    f = flags(r)
    s = 20 if "DECHALLENGE+" in f else 0
    s += 15 if "Death" in r["serious_criteria"] or "Hospitalization" in r["serious_criteria"] else 0
    s -= 20 if "MULTI-SUSPECT" in f else 0
    s -= 20 if "CONFOUNDED" in f else 0
    s += max(0, 12 - 2 * int(r["n_concomitant"] or 0))
    return s + completeness(r) + (5 if hcp_reported(r) else 0)


# ---------------------------------------------------------------------------
# Manual overrides.
#
# Scoring encodes what usually makes a good narrative case; it cannot weigh a
# reviewer's clinical judgement. A slot pinned here is used regardless of rank,
# and pinned ids are reserved before any slot is filled so an earlier slot
# cannot take one. Record the reason — a pin without a rationale is
# indistinguishable from a mistake six months later.
#
# Override ad hoc with --pin slot=id; clear all pins with --no-pins.
# ---------------------------------------------------------------------------
PINNED = {
    "j2": ("23719990",
           "Physician-reported, and metformin is the only concomitant. Metformin is "
           "not a secretagogue, so 'no secretagogue' is positive evidence here rather "
           "than the silence every severe-hypoglycaemia candidate rests on. Trades a "
           "severe PT (Hypoglycaemic unconsciousness) for an evidentiary base that "
           "survives challenge, and adds a positive dechallenge."),
    "expected": ("24417229",
                 "Angioedema and anaphylactic reaction, labeled via 5.4 and 6.2, with a "
                 "16-day onset proxy — tight enough for temporal association to be "
                 "arguable, unlike the 569 days on the auto-pick. Also keeps the package "
                 "from carrying two pancreatitis narratives, since the challenge slot is "
                 "already pancreatitis."),
}

SLOTS = [
    ("j2", "J2 judgment call - hypoglycaemia, no secretagogue",
     _j2_eligible, _j2_score),
    ("challenge", "Dechallenge / rechallenge information",
     lambda r: {"DECHALLENGE+", "RECHALLENGE+"} & flags(r), _challenge_score),
    ("unexpected", "Cleanly unexpected",
     lambda r: "UNEXPECTED-TARGET" in flags(r), _unexpected_score),
    ("confounded", "Causality-confounded",
     lambda r: {"MULTI-SUSPECT", "CONFOUNDED"} & flags(r), _confounded_score),
    ("expected", "Serious and expected",
     lambda r: "ALL-LABELED" in flags(r) and r["serious_criteria"].strip(),
     _expected_score),
]


def show(r, indent="    "):
    pct = 100 * completeness(r) // MAX_COMPLETENESS
    print("%s%s  (v%s)  narrative completeness %d%%"
          % (indent, r["safetyreportid"], r["version"] or "?", pct))
    print("%s  flags       %s" % (indent, r["flags"]))
    print("%s  reactions   %s" % (indent, r["reactions"][:96]))
    if r["unlabeled_terms"].strip():
        print("%s  unlabeled   %s" % (indent, r["unlabeled_terms"][:96]))
    print("%s  patient     %s %s | %s | reporter: %s"
          % (indent, r["age"] or "age ?", r["age_unit"] or "", r["sex"] or "sex ?",
             r["reporter"] or "?"))
    print("%s  exposure    %s | %s | start %s | onset proxy %s d"
          % (indent, r["suspect_product"], r["dose_text"] or "dose ?",
             r["therapy_start"] or "?", r["onset_proxy_days"] or "?"))
    print("%s  indication  %s" % (indent, r["indication"] or "?"))
    print("%s  seriousness %s -> %s" % (indent, r["serious_criteria"] or "?", r["outcome"] or "?"))
    print("%s  action      %s | dechal: %s | rechal: %s"
          % (indent, r["action_with_drug"] or "?",
             r["dechallenge_inferred"] or "-", r["rechallenge"] or "-"))
    conc = r["concomitant_meds"] or "none reported"
    print("%s  conmeds     %s (%s)" % (indent, conc[:80], r["n_concomitant"]))
    if r["other_suspect_drugs"].strip():
        print("%s  co-suspect  %s" % (indent, r["other_suspect_drugs"][:80]))
    if r["secretagogue_or_insulin"].strip():
        print("%s  SECRETAGOGUE/INSULIN: %s" % (indent, r["secretagogue_or_insulin"]))
    if "J2-CANDIDATE" in flags(r) and not int(r["n_concomitant"] or 0):
        print("%s  CAVEAT      no concomitants reported, so 'no secretagogue' is absence"
              % indent)
        print("%s              of evidence, not evidence of absence. State this."
              % indent)
    print("%s  raw         output/raw/%s.json" % (indent, r["safetyreportid"]))


def main():
    slot_names = [k for k, _l, _e, _s in SLOTS]
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=int, default=1, help="alternates to show per slot")
    ap.add_argument("--out", default=OUT, help="where to write the selected cases CSV")
    ap.add_argument("--pin", action="append", default=[], metavar="SLOT=ID",
                    help="force a slot to a case id (repeatable); overrides PINNED")
    ap.add_argument("--no-pins", action="store_true",
                    help="ignore PINNED and select everything automatically")
    args = ap.parse_args()

    pins = {} if args.no_pins else {k: v for k, v in PINNED.items()}
    for spec in args.pin:
        if "=" not in spec:
            print("--pin expects SLOT=ID, got %r" % spec)
            return 1
        slot, rid = spec.split("=", 1)
        if slot not in slot_names:
            print("unknown slot %r — expected one of %s" % (slot, ", ".join(slot_names)))
            return 1
        pins[slot] = (rid.strip(), "pinned on the command line")

    if not os.path.exists(CSV):
        print("No %s — run src/faers_screen.py first." % CSV)
        return 1
    rows = list(csv.DictReader(open(CSV)))
    by_id = {r["safetyreportid"]: r for r in rows}
    print("%d screened cases\n" % len(rows))

    # Validate pins up front, so a typo fails loudly instead of silently
    # falling back to an automatic pick that looks deliberate.
    for slot, (rid, _why) in sorted(pins.items()):
        if rid not in by_id:
            print("PIN ERROR: %s=%s is not in candidates.csv." % (slot, rid))
            print("           Re-run the screen, or check the id.")
            return 1
    if len({rid for rid, _ in pins.values()}) != len(pins):
        print("PIN ERROR: the same case is pinned to more than one slot.")
        return 1

    # Reserve pinned cases before any slot is filled, so an earlier slot in the
    # scarcest-first order cannot consume one.
    reserved = {rid for rid, _ in pins.values()}

    used, picks = set(), []
    for key, label, eligible, score in SLOTS:
        if key in pins:
            rid, why = pins[key]
            pick = by_id[rid]
            used.add(rid)
            picks.append((key, pick, "pinned", why))
            print("=" * 78)
            print("%-12s %s" % (key.upper(), label))
            print("             PINNED — manual override, not selected by rank")
            print("=" * 78)
            if not eligible(pick):
                print("  WARNING: this case does not meet the slot's eligibility rule.")
                print("           Honouring the pin, but the slot's premise may not hold.")
            if not writable(pick):
                print("  WARNING: below %d%% narrative completeness." % MIN_COMPLETENESS_PCT)
            print("  %s" % why)
            print()
            show(pick)
            print()
            continue
        pool = [r for r in rows if eligible(r) and r["safetyreportid"] not in used
                and r["safetyreportid"] not in reserved]
        total = sum(1 for r in rows if eligible(r))
        rich = [r for r in pool if writable(r)]
        note = ""
        if rich:
            pool = rich
        elif pool:
            note = "  (none reach %d%% completeness — best available shown)" % MIN_COMPLETENESS_PCT
        print("=" * 78)
        print("%-12s %s" % (key.upper(), label))
        print("             %d candidates, %d unassigned, %d writable%s"
              % (total, len(rows) and len([r for r in rows if eligible(r)
                                           and r["safetyreportid"] not in used]),
                 len(rich), note))
        print("=" * 78)
        if not pool:
            print("    NO CANDIDATE LEFT — relax a constraint or accept a reused case.\n")
            continue
        pool.sort(key=score, reverse=True)
        pick = pool[0]
        used.add(pick["safetyreportid"])
        picks.append((key, pick, "auto", ""))
        print("  RECOMMENDED")
        show(pick)
        for alt in pool[1:args.depth]:
            print("\n  alternate")
            show(alt)
        print()

    print("=" * 78)
    print("PACKAGE")
    print("=" * 78)
    for key, r, mode, _why in picks:
        print("  %-12s %-12s %-8s %s"
              % (key, r["safetyreportid"], "(pinned)" if mode == "pinned" else "",
                 r["reactions"][:44]))

    if picks:
        label = {k: lbl for k, lbl, _e, _s in SLOTS}
        cols = ["slot", "slot_description", "selection_mode", "selection_reason",
                "narrative_completeness_pct", "selection_caveat"] + list(rows[0].keys())
        with open(args.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for key, r, mode, why in picks:
                caveat = ""
                if "J2-CANDIDATE" in flags(r) and not int(r["n_concomitant"] or 0):
                    caveat = ("No concomitants reported: 'no secretagogue' is absence of "
                              "evidence, not evidence of absence.")
                if is_neoplasm(r):
                    caveat = (caveat + " " if caveat else "") + \
                        "Malignancy: latency is not derivable from a spontaneous report."
                row = dict(r)
                row.update({
                    "slot": key,
                    "slot_description": label[key],
                    "selection_mode": mode,
                    "selection_reason": why,
                    "narrative_completeness_pct": 100 * completeness(r) // MAX_COMPLETENESS,
                    "selection_caveat": caveat,
                })
                w.writerow(row)
        print("\n  -> %s" % args.out)
    print("\nEvery field above is coded. FAERS public data has no narrative text,")
    print("so each write-up is a reconstruction — read output/raw/<id>.json before")
    print("drafting, and see docs/uspi-expectedness.md for the expectedness basis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
