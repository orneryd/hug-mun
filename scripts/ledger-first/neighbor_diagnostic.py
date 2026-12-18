"""Post hoc only. Identify which rejected proposals could change a date pair."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save
from neighbor_audit import references
from neighbor_trial import ARMS, attach, decide, proof
from reader import load
from temporal_packets import CHANNELS, groups


def diagnose(lab, prior, base, hybrid, notes):
    selected = load(prior / "selected.json")["broad"]
    votes = {(g["name"], g["side"]): g["rows"] for g in load(lab / "votes.json")}
    calendar = load(lab / "calendar/packets.json")
    controls = []
    for i in range(11):
        day, guard = decide(votes[f"demo-{i}", "A"])[1]
        controls.append(
            {
                "example": i,
                "expected": int(i in (0, 5, 6, 10)),
                "primary": int(bool(day)),
                "guard": int(bool(guard)),
            }
        )
    save(notes / "controls.csv", controls)
    recorded = {(r["name"], r["arm"]): r for r in csv_rows(notes / "ordered.csv")}
    diag = []
    sets = []
    for (name, row), old in zip(
        selected.items(), load(prior / "typed.json")[2::3], strict=True
    ):
        scope, num = name.rsplit("-", 1)
        refs = references(
            load(base / "data" / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]
        )
        for method in ("without_near_witness", "veto_self", "veto_far"):
            sides = {}
            for s in "AB":
                candidates = votes.get((name, s), [])
                if method == "without_near_witness":
                    sides[s] = [
                        x | {"witness": True} if x["kind"] == "near" else x
                        for x in candidates
                        if x["kind"] in ARMS[:2]
                    ]
                else:
                    use = [
                        x
                        for x in candidates
                        if method == "veto_far" or x["kind"] == "self"
                    ]
                    sides[s] = use if decide(use)[1][1] else []
                sets.append(sides[s])
            proposal, new = attach(old, row["refs"], sides)
            days = [proposal["day" + s] for s in "AB"]
            arm = "far" if method == "veto_far" else "self"
            changed = any(x["kind"] == "near" for x in new.values())
            diag.append(
                {
                    "name": name,
                    "method": method,
                    "near_used": int(changed),
                    "both": int(all(days)),
                    "match": int(days == refs) if refs else None,
                    "mismatch": int(all(days) and days != refs) if refs else None,
                    "previous_match": recorded[name, arm]["match"],
                }
            )
    assert proof("Neighbor", sets) == list(map(decide, sets))
    save(notes / "diagnostic.csv", diag)
    print(Counter((x["method"], x["near_used"], x["both"], x["match"]) for x in diag))
    errors = []
    for (name, arm), r in recorded.items():
        if arm != "self" or r["mismatch"] != "1":
            continue
        key, num = name.rsplit("-", 1)
        q, ranks = list(groups(hybrid, key))[int(num) - 1]
        p = calendar[name]
        assert q == p["question"]
        src = load(base / "data" / key / "rubrics.json")["temporal_reasoning"][
            int(num) - 1
        ]
        for turn in sorted(
            {i + 1 for i in src["source_chat_ids"]["second_event"]}
            | {x["turn"] for x in selected[name]["right"]}
        ):
            errors.append(
                {
                    "name": name,
                    "turn": turn,
                    "shown": int(turn in p["ids"]),
                    "union": int(turn in p["union"]),
                    **{
                        field: channel.index(turn) + 1 if turn in channel else None
                        for field, channel in zip(CHANNELS, ranks, strict=True)
                    },
                }
            )
    if errors:
        save(notes / "trace.csv", errors)


if __name__ == "__main__":
    diagnose(*map(Path, sys.argv[1:]))
