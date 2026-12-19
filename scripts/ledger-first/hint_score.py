"""Post-freeze evaluation of the shared masked passages."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from frame_score import interval
from hint_panel import ARMS
from measure import save, sha
from reader import digest, load
from resolve_audit import labels


def grade(b, old, prev, att, an, lab, out):
    for folder, manifest in ((lab, out), (att, an)):
        for entry in csv_rows(manifest / "manifest.csv"):
            assert sha(folder / entry["file"]) == entry["sha256"]
    credit = old / "base/notes/temporal-compounds/credit.csv"
    assert sha(credit) == sha(an.parent / "temporal-compounds/revised/credit.csv")
    answers = {r["name"]: r for r in csv_rows(credit) if r["arm"] == "replace"}
    packets = load(prev / "split/packets.json")
    historical = {r["name"]: r for r in load(att / "selected.json")}
    panel = load(lab / "selected.json")
    gold = {name: (g, reference(q)) for name, q, _, g in labels(b)}
    assert (
        len(gold)
        == len(answers)
        == len(historical)
        == len(panel)
        == len({r["name"] for r in panel})
        == 200
    )
    arms = ("historical", *ARMS)
    scores = defaultdict(Counter)
    comparisons = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    pairs = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    traces = []
    for r in panel:
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        original = historical[name]
        assert (
            r["packet"]
            == original["packet"]
            == answers[name]["packet"]
            == digest(packets[name]["evidence"])
        )
        assert r["reader"] == original["reader"] == digest(packets[name])
        assert len(packets[name]["evidence"]) <= 16000
        targets, days = gold[name]
        if not targets:
            continue
        r["historical"] = original["window"]
        first_hits = Counter()
        strict = Counter()
        for i, target in enumerate(targets):
            fallback = r["hybrid"][i]
            first = {a: r[a][i]["turn"] or fallback for a in arms}
            hits = {a: int(first[a] in target) for a in arms}
            for a in arms:
                x = r[a][i]
                c = scores[a]
                c["mapped"] += 1
                c["picked"] += int(bool(x["uid"]))
                c["wrong_turn"] += int(bool(x["uid"]) and x["turn"] not in target)
                c["correct_turn"] += int(x["turn"] in target)
                c["collisions"] += int(x["collision"])
                c["day_comparable"] += int(bool(x["uid"] and days[i]))
                c["day_match"] += int(compatible(x["date"], days[i]))
                exact = int(x["turn"] in target and compatible(x["date"], days[i]))
                c["turn_day"] += exact
                strict[a] += exact
                c["first"] += hits[a]
                first_hits[a] += hits[a]
                diff = hits[a] - hits["plain"]
                c["win"] += int(diff > 0)
                c["loss"] += int(diff < 0)
                c["different_first"] += int(first[a] != first["plain"])
                comparisons[a][scope][0] += diff
                comparisons[a][scope][1] += 1
            traces.append(
                {
                    "name": name,
                    "side": "AB"[i],
                    **{a: first[a] for a in arms},
                    **{a + "_hit": hits[a] for a in arms},
                    **{a + "_id": r[a][i]["uid"] for a in arms},
                }
            )
        for a in arms:
            c = scores[a]
            c["pairs"] += 1
            c["both_first"] += int(first_hits[a] == 2)
            c["both_turn_day"] += int(strict[a] == 2)
            pairs[a][scope][0] += int(first_hits[a] == 2) - int(
                first_hits["plain"] == 2
            )
            pairs[a][scope][1] += 1
    summary = []
    for a in arms:
        c = scores[a]
        assert c["mapped"] == 390 and c["pairs"] == 195
        lo, hi = interval(comparisons[a])
        pl, ph = interval(pairs[a])
        summary.append(
            {
                "method": a,
                **c,
                "low_pp": lo,
                "high_pp": hi,
                "pair_low_pp": pl,
                "pair_high_pp": ph,
            }
        )
    assert (
        scores["historical"]["first"] == 213
        and scores["historical"]["both_first"] == 78
    )
    save(out / "scores.csv", summary)
    save(out / "positions.csv", traces)
    save(
        out / "answer-replay.csv",
        [
            {
                "view": v,
                "unchanged": len(panel),
                "max_chars": max(len(p["evidence"]) for p in packets.values()),
                "credit": sum(float(x[v]) for x in answers.values()),
                "direct": sum(int(x["direct"]) for x in answers.values()),
            }
            for v in ("original", "corrected")
        ],
    )
    controls = []
    for source, folder in (("earlier", an), ("constrained", out)):
        t = csv_rows(folder / "controls.csv")
        spot = csv_rows(folder / "spot.csv")
        controls.append(
            {
                "version": source,
                "controls": len(t),
                "status": sum(x["want"] == x["status"] for x in t),
                "actor_matches": sum(x["actor_ok"] == "1" for x in t),
                "actor_n": sum(bool(x["actor_ok"]) for x in t),
                "action_matches": sum(x["action_ok"] == "1" for x in t),
                "action_n": sum(bool(x["action_ok"]) for x in t),
                "false_occurrence": sum(
                    int(x["false_occurrence"])
                    if source == "constrained"
                    else int(
                        x["want"] != "O" and x["status"] == "O" and x["offered"] == "1"
                    )
                    for x in t
                ),
                "sample": len(spot),
                "sample_status": sum(int(x["status_ok"]) for x in spot),
                "sample_action": sum(int(x["action_ok"]) for x in spot),
            }
        )
    save(out / "control-score.csv", controls)


if __name__ == "__main__":
    grade(*map(Path, sys.argv[1:]))
