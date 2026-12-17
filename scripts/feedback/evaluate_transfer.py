"""Compare feedback donors under a common candidate cap and two vector budgets."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from transfer import MODELS, OUTPUT, STUDY, budget, prior_study, select


def prepare(split, sensitivity=False):
    prefix = "check-" if sensitivity else ""
    previous = json.loads((STUDY / (split + ".json")).read_text())
    ranks = json.loads((OUTPUT / (prefix + split + ".json")).read_text())
    inputs = prior_study.read(split, "inputs")
    assert len(inputs) == 70
    cases = []
    for row, f, r in zip(previous, inputs, ranks, strict=True):
        original, plans = select(row, f, r["order"], sensitivity)
        old = prior_study.choose(row, f)
        prior = {m: old[m, "feedback", "packed"] for m in (("mini", "m3") if sensitivity else MODELS)}
        cap = len(plans["mini", "mini", 40]["matched"])
        assert cap <= original and len(plans) == (6 if sensitivity else 32)
        if cap == original:
            assert all(plans[m, m, 40]["packed"] == prior[m] for m in prior)
        cases.append((f, prior, plans, original, cap))
    return cases


def trial(split, cases):
    refs = prior_study.read(split, "references")
    for q, ((f, prior, plans, original, cap), ref) in enumerate(zip(cases, refs, strict=True), 1):
        modes = ["all"] if split == "500K" else ["lower", "upper"]
        if split == "1M" and not ref["ambiguous"]:
            modes.append("unique")
        groups = ref["groups"]
        for mode in modes:

            def measure(items, groups=groups, strict=mode != "upper"):
                return prior_study.score(groups, set(items), strict)[:2]

            old = {m: measure(v)[1] for m, v in prior.items()}
            for (m, donor, depth), plan in plans.items():
                result = {
                    "split": split,
                    "mode": mode,
                    "q": q,
                    "thread": ref["thread"],
                    "model": m,
                    "donor": donor,
                    "depth": 40 if depth == "shared" else depth,
                    "dense": donor if depth == "shared" else m,
                    "cap": cap,
                    "old_cap": original,
                    "groups": len(groups),
                    "prior": old[m],
                }
                for stage, items in plan.items():
                    cost = sum(f["costs"][p] for p in items)
                    if stage == "matched":
                        assert len(set(items)) == len(items) == cap
                    else:
                        assert items == sorted(set(items)) and cost <= 20000
                    hits, complete = measure(items)
                    result[stage + "_hits"] = hits
                    result[stage] = complete
                    if stage == "packed":
                        result["chars"] = cost
                yield result


def summarize(groups):
    for (split, mode, m, donor, depth), rows in groups.items():
        assert len(rows) == (62 if mode == "unique" else 70)
        own = groups[split, mode, m, m, 40 if depth == "shared" else depth]
        standard = groups[split, mode, m, m, 40]
        assert [r["q"] for r in rows] == [r["q"] for r in own] == [r["q"] for r in standard]
        calls, slots = budget(m, donor, depth)
        result = {
            "split": split,
            "mode": mode,
            "model": m,
            "donor": donor,
            "depth": 40 if depth == "shared" else depth,
            "dense": donor if depth == "shared" else m,
            "calls": calls,
            "slots": slots,
            "questions": len(rows),
        }
        for key in (
            "cap",
            "groups",
            "matched_hits",
            "matched",
            "ranked_hits",
            "ranked",
            "packed_hits",
            "packed",
            "prior",
        ):
            result[key] = sum(r[key] for r in rows)
        pairs = [
            {"thread": r["thread"], "complete": r["packed"], "baseline": b["packed"]}
            for r, b in zip(rows, own, strict=True)
        ]
        for name, base in (("own", own), ("standard", standard)):
            changes = [a["packed"] - b["packed"] for a, b in zip(rows, base, strict=True)]
            result[name + "_wins"] = changes.count(1)
            result[name + "_losses"] = changes.count(-1)
        delta = [""] * 6
        if mode in ("all", "unique") and {m, donor} == {"mini", "m3"}:
            delta = prior_study.paired(pairs)
        result.update(delta_pp=delta[0], lo_pp=delta[1], hi_pp=delta[2], sign_p=delta[5])
        yield result


def evaluate(out, sensitivity=False):
    prefix = "check-" if sensitivity else ""
    plans = {s: prepare(s, sensitivity) for s in prior_study.SPLITS}
    detail = [r for s, cases in plans.items() for r in trial(s, cases)]
    groups = defaultdict(list)
    for r in detail:
        key = tuple(r[k] for k in ("split", "mode", "model", "donor"))
        depth = "shared" if r["dense"] != r["model"] else r["depth"]
        groups[(*key, depth)].append(r)
    prior_study.write(out, prefix + "by-question.csv", detail)
    prior_study.write(out, prefix + "summary.csv", list(summarize(groups)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    for check in (False, True):
        evaluate(Path(sys.argv[1]), check)
