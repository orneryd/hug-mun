"""Exploratory attrition and shared-model agreement. Requires a frozen panel."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, gap, reference
from clauses import csv_rows
from frame_score import interval
from measure import save, sha
from reader import load
from resolve_audit import labels


def offered(plan):
    lists = [v for _, options in plan for v in options]
    return lists or [[], []]


def audit(b, part, lab, out):
    for r in csv_rows(out / "manifest.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    results = load(lab / "selected.json")
    plans = load(lab / "choices.json")
    mentions = {x["uid"]: x for x in load(lab / "mentions.json")}
    ranks = {
        x["name"]: [v["views"]["hybrid"] for v in x["sides"]]
        for x in load(part / "predictions.json")
    }
    gold = {name: (g, reference(q)) for name, q, _, g in labels(b)}
    gate = Counter()
    categories = defaultdict(Counter)
    availability = defaultdict(Counter)
    paired = defaultdict(lambda: [0, 0])
    diagnostic = []
    for r in results:
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        targets, days = gold[name]
        if not targets:
            continue
        pool = plans[name]
        structured = offered(pool["joint"])
        plain = offered(pool["window"])
        assert offered(pool["single"]) == structured
        active = 0
        for j, goal in enumerate(targets):
            assert set(structured[j]) <= set(plain[j])
            gate["mapped"] += 1
            gate["in_rank"] += int(bool(goal.intersection(ranks[name][j])))
            for mode, choices in (("window", plain), ("structured", structured)):
                cited = [mentions[u] for u in choices[j] if mentions[u]["turn"] in goal]
                gate[mode + "_cited"] += int(bool(cited))
                gate[mode + "_multi"] += int(len(cited) > 1)
                gate[mode + "_cited_day"] += int(
                    any(
                        compatible([x["year"], x["month"], x["day"]], days[j])
                        for x in cited
                    )
                )
            w, x = r["window"][j], r["joint"][j]
            # Post-score breakdown. These strata use labels and cannot route queries.
            source = [mentions[u] for u in plain[j] if mentions[u]["turn"] in goal]
            if not source:
                group = "neither"
            elif any(v["attached"] for v in source):
                group = "both"
            elif all(v["kind"] == "invalid" for v in source):
                group = "only_window_invalid"
            elif all(v["kind"] in {"U", "N"} for v in source):
                group = "only_window_uncertain_or_denied"
            elif all(v["kind"] in {"O", "P", "D"} for v in source):
                group = "only_window_no_action"
            else:
                group = "only_window_mixed"
            stats = availability[group]
            stats["positions"] += 1
            stats["window_first"] += int((w["turn"] or r["hybrid"][j]) in goal)
            stats["joint_first"] += int((x["turn"] or r["hybrid"][j]) in goal)
            stats["window_selected_hit"] += int(w["turn"] in goal)
            stats["joint_selected_hit"] += int(x["turn"] in goal)
            same = bool(x["uid"] and x["uid"] == w["uid"])
            chosen = x["turn"] if same else r["hybrid"][j]
            correct = int(chosen in goal)
            gate["agreement_first"] += correct
            active += correct
            paired[scope][0] += correct - int(r["details"][j] in goal)
            paired[scope][1] += 1
            if x["uid"]:
                for label in ("all", "agreed" if same else "other", x["role"]):
                    c = categories[label]
                    c["selections"] += 1
                    c["turn_hit"] += int(x["turn"] in goal)
                    c["turn_miss"] += int(x["turn"] not in goal)
                    c["comparable"] += int(bool(days[j]))
                    c["turn_and_day"] += int(
                        x["turn"] in goal and compatible(x["date"], days[j])
                    )
                    c["different_day"] += int(
                        bool(days[j]) and not compatible(x["date"], days[j])
                    )
                diagnostic.append(
                    {
                        "name": name,
                        "side": "AB"[j],
                        "agreed": int(same),
                        "role": x["role"],
                        "turn_hit": int(x["turn"] in goal),
                        "reference_day": int(bool(days[j])),
                        "day_hit": int(compatible(x["date"], days[j]))
                        if days[j]
                        else "",
                    }
                )
        gate["agreement_both_first"] += int(active == 2)
        left, right = r["joint"]
        if left["role"] == right["role"] == "O":
            gate["occurrence_pairs"] += 1
            d = gap(left["date"], right["date"])
            gate["occurrence_full_dates"] += int(d is not None)
            gate["occurrence_strict"] += int(
                all(
                    z["turn"] in g and compatible(z["date"], v)
                    for z, g, v in zip(r["joint"], targets, days, strict=True)
                )
            )
            if d is not None and gap(*days) is not None:
                gate["occurrence_comparable"] += 1
                gate["occurrence_equal_gap"] += int(d == gap(*days))
    lo, hi = interval(paired)
    save(out / "attrition.csv", [dict(gate) | {"low_pp": lo, "high_pp": hi}])
    save(
        out / "agreement.csv",
        [{"group": k, **v} for k, v in sorted(categories.items())],
    )
    save(out / "agreement-positions.csv", diagnostic)
    save(
        out / "availability.csv",
        [{"group": key, **counts} for key, counts in sorted(availability.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
