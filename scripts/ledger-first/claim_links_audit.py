"""Post-score audit of source anchoring. Never changes a prediction."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from claim_links import clause_check, link, valid, within
from claim_links_luna import ROLES, read
from clauses import csv_rows
from comparable import archive, signature
from contradiction_trial import records
from measure import save
from reader import digest
from resolve_audit import labels


def audit(s, notes, lab, prior):
    out = lab / "output"
    raw = read(s, notes)
    old = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    targets = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    fills = {
        (r["name"], r["side"])
        for r in csv_rows(prior / "output/changes.csv")
        if r["arm"] == "both"
    }
    selected = {
        (r["name"], r["side"]): r
        for r in csv_rows(out / "decisions.csv")
        if r["arm"] == "both" and int(r["uid"])
    }
    summary = defaultdict(Counter)
    examples = []
    clauses = defaultdict(Counter)
    for n, _, _, _, bank in records(s, notes, prior / "prior/prior"):
        if n not in targets:
            continue
        refs, points = targets[n]
        for i, k in enumerate("ab"):
            if (n, k) not in selected:
                continue
            r = selected[n, k]
            w = bank[int(r["uid"]) // 2]
            match = int(
                w.turn in refs[i]
                and compatible([w.src["year"], *divmod(w.src["day"], 100)], points[i])
            )
            key = ("source", digest(w.words))
            act = signature(w.words, old[key].get("a", {}))["action"]
            cs = [c for c in raw[key].values() if c["state"] != "absent"]
            active = [link(w.words, c, act) for c in cs]
            assert [x["claim"] for x in active if valid(x)] == list(
                map(int, r["eligible"].split())
            )
            mark = w.words.index("TARGET") + 1
            for e, c in zip(active, cs, strict=True):
                e["proposal"] = c
                e["contains"] = 1 <= c["lo"] <= mark <= c["hi"]
                e["pointers"] = within(c)
                e["ordered"] = c["action"] < mark and c["predicate"] < mark
            why = "absent"
            for criterion, test in [
                ("unsupported_role", lambda e: 1 <= e["claim"] <= 5),
                ("not_asserted", lambda e: e["stated"]),
                ("missed_date", lambda e: e["contains"]),
                ("index_outside", lambda e: e["pointers"]),
                ("date_before_predicate", lambda e: e["ordered"]),
                ("clause_guard", lambda e: e["anchored"]),
                ("predicate_mismatch", lambda e: e["aligned"]),
                ("cue_not_confirmed", lambda e: e["cue"]),
            ]:
                if not active:
                    break
                if criterion == "clause_guard" and not any(
                    x["anchored"] for x in active
                ):
                    failures = sorted(
                        {clause_check(w.words, x["proposal"], mark)[0] for x in active}
                    )
                    reason = " ".join(failures)
                    assert reason
                    clauses[reason]["selected"] += 1
                    clauses[reason]["matches"] += match
                active = list(filter(test, active))
                why = "grounded" if active else criterion
            summary[why]["selected"] += 1
            summary[why]["matches"] += match
            if (n, k) in fills:
                examples.append(
                    {
                        "name": n,
                        "side": k,
                        "match": match,
                        "roles": " ".join(c["role"] for c in cs),
                        "states": " ".join(c["state"] for c in cs),
                        "wanted": ROLES[int(r["wanted"])],
                        "full": r["full"],
                        "first_source_check": why,
                    }
                )
    assert len(examples) == 8 and sum(c["selected"] for c in summary.values()) == 270
    save(out / "source-audit.csv", [{"first": k, **v} for k, v in summary.items()])
    save(out / "fills.csv", examples)
    assert (
        sum(c["selected"] for c in clauses.values())
        == summary["clause_guard"]["selected"]
    )
    save(out / "clauses.csv", [{"reason": k, **v} for k, v in clauses.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
