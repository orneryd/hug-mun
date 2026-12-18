"""Scoring only. Read labels after predictions are frozen."""

import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from attach_select import ARMS
from clauses import csv_rows
from field_retain import mentions
from frame_score import interval
from measure import save, sha
from reader import digest, load
from resolve_audit import labels


def reference(q):
    points = q.get("time_points")
    if not isinstance(points, list) or len(points) != 2:
        return [None, None]
    result = []
    for text in points:
        days = list(mentions(text)) if isinstance(text, str) else []
        if len(days) == 1:
            _, _, month, day, year = days[0]
            result.append([year, month, day])
        else:
            result.append(None)
    return result


def compatible(a, b):
    return bool(a and b and a[1:] == b[1:] and (not a[0] or not b[0] or a[0] == b[0]))


def gap(a, b):
    if not (a and b and a[0] and b[0]):
        return None
    return (date(*b) - date(*a)).days


def score(b, old, prev, lab, out):
    for r in csv_rows(out / "manifest.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    data = load(lab / "selected.json")
    packets = load(prev / "split/packets.json")
    credit = old / "base/notes/temporal-compounds/credit.csv"
    archive = Path(__file__).resolve().parents[2] / "notes/ai-generated"
    assert sha(credit) == sha(archive / "temporal-compounds/revised/credit.csv")
    answers = {r["name"]: r for r in csv_rows(credit) if r["arm"] == "replace"}
    gold = {name: (g, reference(q)) for name, q, _, g in labels(b)}
    assert (
        len(data) == len({x["name"] for x in data}) == len(answers) == len(gold) == 200
    )
    paired = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    tally = defaultdict(Counter)
    outcomes = []
    matches = []
    for row in data:
        name = row["name"]
        scope = name.rsplit("-", 1)[0]
        assert row["reader"] == digest(packets[name])
        assert (
            row["packet"]
            == answers[name]["packet"]
            == digest(packets[name]["evidence"])
        )
        assert len(packets[name]["evidence"]) <= 16000
        targets, days = gold[name]
        if not targets:
            continue
        both = Counter()
        for i, target in enumerate(targets):
            base = row["hybrid"][i]
            front = {"hybrid": base, "details": row["details"][i]}
            for arm in ARMS:
                x = row[arm][i]
                front[arm] = x["turn"] or base
                c = tally[arm]
                c["offered"] += int(bool(x["offered"]))
                c["collision"] += int(x["collision"])
                c["picked"] += int(bool(x["uid"]))
                c["right_turn"] += int(x["turn"] in target)
                c["wrong_turn"] += int(bool(x["uid"]) and x["turn"] not in target)
                c["ref_day"] += int(bool(days[i]))
                c["comparable"] += int(bool(x["date"] and days[i]))
                hit = compatible(x["date"], days[i])
                c["right_day"] += int(hit)
                c["right_both"] += int(hit and x["turn"] in target)
                c["wrong_day_on_right_turn"] += int(
                    bool(days[i]) and not hit and x["turn"] in target
                )
                c["unknown_year"] += int(bool(x["date"]) and not x["date"][0])
                if x["uid"]:
                    matches.append(
                        {
                            "name": name,
                            "side": "AB"[i],
                            "arm": arm,
                            "id": x["uid"],
                            "turn": x["turn"],
                            "role": x["role"],
                            "turn_hit": int(x["turn"] in target),
                            "day_hit": int(hit) if days[i] else "",
                        }
                    )
            hits = {a: int(t in target) for a, t in front.items()}
            outcomes.append(
                {
                    "name": name,
                    "side": "AB"[i],
                    **front,
                    **{a + "_hit": h for a, h in hits.items()},
                }
            )
            for a, h in hits.items():
                c = tally[a]
                c["mapped"] += 1
                c["first"] += h
                both[a] += h
                d = h - hits["details"]
                c["win"] += int(d > 0)
                c["loss"] += int(d < 0)
                c["changed"] += int(front[a] != base)
                for comp in ("details", "window", "single"):
                    paired[a, comp][scope][0] += h - hits[comp]
                    paired[a, comp][scope][1] += 1
        for a, c in tally.items():
            c["pairs"] += 1
            c["both_first"] += int(both[a] == 2)
            if a in ARMS:
                x, y = row[a]
                c["both_pick"] += int(bool(x["uid"] and y["uid"]))
                c["both_strict"] += int(
                    both[a] == 2
                    and compatible(x["date"], days[0])
                    and compatible(y["date"], days[1])
                )
                diff = gap(x["date"], y["date"])
                expected = gap(*days)
                c["full_dates"] += int(diff is not None)
                c["full_compare"] += int(diff is not None and expected is not None)
                c["equal_signed_gap"] += int(diff is not None and diff == expected)
    assert tally["hybrid"]["first"] == 188 and tally["details"]["first"] == 191
    scores = []
    for a in ("hybrid", "details", *ARMS):
        c = tally[a]
        assert c["mapped"] == 390 and c["pairs"] == 195
        lo, hi = interval(paired[a, "details"])
        scores.append(
            {
                "method": a,
                **{
                    k: c[k]
                    for k in (
                        "mapped",
                        "first",
                        "changed",
                        "pairs",
                        "both_first",
                        "win",
                        "loss",
                    )
                },
                "low_pp": lo,
                "high_pp": hi,
            }
        )
    save(out / "scores.csv", scores)
    save(
        out / "paired.csv",
        [
            {
                "method": "joint",
                "comparison": a,
                "delta_first": tally["joint"]["first"] - tally[a]["first"],
                "low_pp": interval(paired["joint", a])[0],
                "high_pp": interval(paired["joint", a])[1],
            }
            for a in ("details", "window", "single")
        ],
    )
    save(out / "links.csv", [{"method": a, **tally[a]} for a in ARMS])
    save(out / "positions.csv", outcomes)
    if matches:
        save(out / "selections.csv", matches)
    save(
        out / "answer-replay.csv",
        [
            {
                "view": view,
                "unchanged": len(data),
                "max_chars": max(len(p["evidence"]) for p in packets.values()),
                "credit": sum(float(x[view]) for x in answers.values()),
                "direct": sum(int(x["direct"]) for x in answers.values()),
            }
            for view in ("original", "corrected")
        ],
    )
    controls = csv_rows(out / "controls.csv")
    save(
        out / "control-score.csv",
        [
            {
                "total": len(controls),
                "status_correct": sum(x["want"] == x["status"] for x in controls),
                "action_tested": sum(bool(x["action_ok"]) for x in controls),
                "action_correct": sum(x["action_ok"] == "1" for x in controls),
                "actor_tested": sum(bool(x["actor_ok"]) for x in controls),
                "actor_correct": sum(x["actor_ok"] == "1" for x in controls),
                "false_occurrence": sum(
                    x["want"] != "O" and x["status"] == "O" and x["offered"] == "1"
                    for x in controls
                ),
            }
        ],
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
