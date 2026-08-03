#!/usr/bin/env python3
"""Empirical evidence for proposed granularity variants, without MedDRA.

The question a variant poses is whether a MedDRA PT expresses the same clinical
concept as a labeled term. The MedDRA hierarchy would answer it directly, but it
is licensed. This asks FAERS instead: if two PTs name the same thing, cases
reporting them should carry similar *other* reactions.

Method
    For each PT, pull the co-reported reaction profile (openFDA count
    aggregation over cases matching that PT under the base filter), drop the PT
    itself, and normalise to a frequency vector. Compare vectors by cosine
    similarity.

    A raw similarity means nothing on its own, so every variant is scored
    against ALL candidate targets and reported by rank. "Its proposed target
    ranks 1st of 12" is evidence; "0.62" is not.

    A random-pair baseline is printed so the reader can see what an unrelated
    pair scores on this data.

Limits
    Co-reporting similarity is evidence of clinical company, not of MedDRA
    parentage. Two distinct complications of the same syndrome will also look
    alike. Treat a top-rank result as support for a human decision, not as the
    decision. It cannot distinguish a narrower term from a sibling term.

Usage
    python src/variant_evidence.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import faers_screen as fs
import labeled_terms as lt

TOP = 60          # co-reported PTs to profile per term
MIN_CASES = 15    # below this a profile is too sparse to compare


def profile(pt):
    """Normalised co-reported reaction frequencies for cases reporting `pt`."""
    q = fs.BASE + '+AND+patient.reaction.reactionmeddrapt:"%s"' % pt.replace(" ", "+")
    data = fs.fetch(q, count="patient.reaction.reactionmeddrapt.exact")
    if not data or not data.get("results"):
        return None, 0
    rows = data["results"][:TOP]
    self_n = next((r["count"] for r in rows if r["term"].lower() == pt.lower()), 0)
    vec = {r["term"].lower(): float(r["count"]) for r in rows
           if r["term"].lower() != pt.lower()}
    total = sum(vec.values()) or 1.0
    return {k: v / total for k, v in vec.items()}, self_n


def cosine(a, b):
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    na = sum(v * v for v in a.values()) ** 0.5
    nb = sum(v * v for v in b.values()) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


def main():
    # variants still worth testing: those whose target is currently labeled
    pairs = [(pt, meta[0].split(" / ")[0].split(" (")[0].strip())
             for pt, meta in lt.PROPOSED_VARIANTS.items()
             if meta[0].split(" / ")[0].split(" (")[0].strip().lower() in lt.LABELED]
    if not pairs:
        print("No proposed variants with a currently-labeled target.")
        return 0

    targets = sorted({t for _, t in pairs})
    print("testing %d variant(s) against %d candidate target(s)\n" % (len(pairs), len(targets)))

    cache = {}
    for term in [p for p, _ in pairs] + targets:
        key = term.lower()
        if key in cache:
            continue
        vec, n = profile(term)
        cache[key] = (vec, n)
        print("  profiled %-34s %5d cases%s"
              % (term, n, "  (sparse)" if n < MIN_CASES else ""))
        time.sleep(0.3)
    print()

    verdicts = []
    for pt, target in pairs:
        vec, n = cache[pt.lower()]
        if not vec or n < MIN_CASES:
            verdicts.append((pt, target, None, None, n))
            continue
        scored = []
        for cand in targets:
            cvec, cn = cache[cand.lower()]
            if cvec and cn >= MIN_CASES:
                scored.append((cosine(vec, cvec), cand))
        scored.sort(reverse=True)
        rank = next((i + 1 for i, (_, c) in enumerate(scored) if c == target), None)
        sim = next((s for s, c in scored if c == target), None)
        verdicts.append((pt, target, rank, sim, n))
        print("%s  (%d cases)" % (pt, n))
        for i, (s, c) in enumerate(scored[:3], 1):
            mark = " <-- proposed target" if c == target else ""
            print("    %d. %-34s %.3f%s" % (i, c, s, mark))
        if rank and rank > 3:
            print("    ...")
            print("    %d. %-34s %.3f  <-- proposed target" % (rank, target, sim))
        print()

    # baseline: how similar are two unrelated labeled terms on this data?
    print("baseline — similarity between unrelated labeled terms:")
    shown = 0
    for i, a in enumerate(targets):
        for b in targets[i + 1:]:
            va, na = cache[a.lower()]
            vb, nb = cache[b.lower()]
            if va and vb and na >= MIN_CASES and nb >= MIN_CASES:
                print("  %-30s vs %-30s %.3f" % (a, b, cosine(va, vb)))
                shown += 1
            if shown >= 6:
                break
        if shown >= 6:
            break

    print("\nsummary (rank of the proposed target among all candidates):")
    for pt, target, rank, sim, n in verdicts:
        if rank is None:
            print("  %-32s -> %-26s  too sparse (%d cases)" % (pt, target, n))
        else:
            verdict = "SUPPORTED" if rank == 1 else ("weak" if rank <= 3 else "NOT SUPPORTED")
            print("  %-32s -> %-26s  rank %d, cos %.3f  %s"
                  % (pt, target, rank, sim, verdict))
    print("\nRank 1 supports the mapping. It does not prove MedDRA parentage —")
    print("a sibling term under the same syndrome ranks 1st too. Human call.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
