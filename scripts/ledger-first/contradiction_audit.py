"""Exploratory coverage of comparable fields. Run only after scoring."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from contradiction import FIELD_NAMES, canon, extract, inspect
from contradiction_trial import STRICT, readings, records
from fact_times import ROLES
from fact_times_trial import questions
from measure import save
from qualified_trial import spans
from resolve_audit import labels


def audit(s, notes, lab, prior):
    out = lab / "output"
    keys = {n for n, _, _, g in labels(s / "beam-full-2026-12-17") if g}
    choices = {
        (r["name"], r["side"]): r
        for r in csv_rows(out / "selections.csv")
        if r["arm"] == "names"
    }
    losses = {
        (r["name"], r["side"])
        for r in csv_rows(notes / "temporal-reconsider/results/changes.csv")
        if r["arm"] == "open" and r["old_day"] == "1" and r["new_day"] == "0"
    }
    changed = {
        (r["name"], r["side"]): r
        for r in csv_rows(out / "changes.csv")
        if r["arm"] == "role"
    }
    queries = dict(
        readings(s, notes, dict(questions(s, notes, False)), dict(spans(s, notes)))
    )
    totals = defaultdict(Counter)
    reasons = defaultdict(Counter)
    roles = []
    for n, scope, _, _, bank in records(s, notes, prior):
        if n not in keys:
            continue
        for k in "ab":
            q = queries[n][k]
            r = choices[n, k]
            for group, uid in [
                ("guard", int(r["old"])),
                ("lost_challenger", int(r["open_uid"]) if (n, k) in losses else 0),
            ]:
                if not uid:
                    continue
                w = bank[uid // 2]
                sig, _ = inspect(w, scope, q)
                words, kind = extract(w)
                linked = q.verb and sum(canon(t) == q.verb for t in words) == 1
                if not any(q.expected.get(key) for key in STRICT):
                    why = "no_explicit_question_field"
                elif not words:
                    why = "excluded_clause"
                elif not linked:
                    why = "no_unique_action_match"
                elif not any(sig[key] for key in STRICT):
                    why = "no_comparable_value"
                elif any(sig[key] < 0 for key in STRICT):
                    why = "conflict"
                else:
                    why = "agreement"
                reasons[group][why] += 1
                for key in FIELD_NAMES:
                    c = totals[group, key]
                    c["n"] += 1
                    c["requested"] += bool(q.expected.get(key))
                    c["agree"] += sig[key] == 1
                    c["conflict"] += sig[key] < 0
                if group == "guard" and sig["role"] < 0:
                    row = changed.get((n, k))
                    roles.append(
                        {
                            "name": n,
                            "side": k,
                            "question": ROLES[q.expected["role"]],
                            "source": ROLES[kind],
                            "locked": r["locked"],
                            "day_match": row["old_day"] if row else "",
                        }
                    )
    assert [sum(reasons[k].values()) for k in ("guard", "lost_challenger")] == [262, 19]
    save(
        out / "coverage.csv",
        [{"group": g, "field": f, **c} for (g, f), c in totals.items()],
    )
    save(
        out / "availability.csv",
        [
            {"group": g, "first_condition": k, "count": v}
            for g, t in reasons.items()
            for k, v in sorted(t.items())
        ],
    )
    save(out / "roles.csv", roles)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
