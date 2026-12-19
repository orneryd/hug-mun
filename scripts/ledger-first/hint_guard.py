"""Compare actual selection payloads to Lean, then freeze decisions before scoring."""

import json
import sys
from pathlib import Path

from attach_guard import EMPTY, candidate, keep
from axes_trial import excerpt
from endpoint_refs import fragments
from hint_luna import decode
from hint_panel import ARMS, LIMIT, read_codes, selection
from leads_luna import identity
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load


def guard(part, prev, lab, out):
    packets = load(prev / "split/packets.json")
    panels = load(part / "predictions.json")
    records = {r["uid"]: r for r in load(lab / "records.json")}
    plans = load(lab / "plans.json")
    codes = read_codes(lab / "picks.csv")
    tests = load(lab / "checks.json")
    answers = []
    decisions = []
    expected = []
    rows = []
    used = set()
    for row in panels:
        name = row["name"]
        packet = packets[name]
        assert (
            digest(packet) == row["reader"]
            and digest(packet["evidence"]) == row["packet"]
            and len(packet["evidence"]) <= LIMIT
        )
        plan = plans[name]
        scope = name.rsplit("-", 1)[0]
        result = {"name": name, "reader": row["reader"], "packet": row["packet"]}
        for baseline in ("hybrid", "details"):
            result[baseline] = [
                s["views"][baseline][0] if s["views"][baseline] else 0
                for s in row["sides"]
            ]
        ids = plan["ids"]
        pools = [[records[i] for i in group] for group in ids]
        for arm in ARMS:
            h = plan[arm]
            indexes = [0, 0]
            if h:
                req, _, _ = selection(fragments(packet["question"]), pools, arm)
                assert identity(req) == h
                used.add(h)
                data = json.loads(req["input"])
                answers.append(
                    [
                        len(req["input"]),
                        [
                            [
                                [
                                    group[v["number"] - 1],
                                    [v["passage"], v.get("hint", "")],
                                ]
                                for v in side["choices"]
                            ]
                            for group, side in zip(ids, data, strict=True)
                        ],
                    ]
                )
                reply = decode(req, codes[h])
                if reply:
                    indexes = [reply["left"], reply["right"]]
            else:
                assert not any(ids)
            sides = []
            for group, i, s in zip(ids, indexes, row["sides"], strict=True):
                ranked = s["views"]["hybrid"]
                assert len(ranked) <= 24 and 0 <= i <= len(group)
                q = {
                    "scope": scope,
                    "ranked": ranked,
                    "offered": group,
                    "structured": False,
                }
                r = records[group[i - 1]] if i else EMPTY
                m = {k: r[k] for k in EMPTY}
                m["visible"] = bool(
                    i
                    and r["text"]
                    and r["text"] in excerpt(packet["evidence"], r["turn"])
                )
                sides.append((q, m))
            candidates = [candidate(q, m) for q, m in sides]
            choices = []
            for (q, m), rival in zip(sides, reversed(candidates), strict=True):
                decision = keep(q, m, rival)
                decisions.append({"q": q, "m": m, "rival": rival})
                expected.append(decision)
                uid, (role, date) = decision
                assert role == ("lead" if uid else "")
                choices.append(
                    {
                        "uid": uid,
                        "turn": m["turn"] if uid else 0,
                        "date": date,
                        "collision": bool(rival and rival == m["uid"]),
                    }
                )
            result[arm] = choices
        rows.append(result)
    assert used == set(codes) and len(tests) == len(answers)
    for i in range(0, len(tests), 100):
        assert proof("OptionalHints", tests[i : i + 100]) == answers[i : i + 100]
    assert len(decisions) == 1200 and proof("DateAttachment", decisions) == expected
    print("matched", len(tests), "renderings and", len(decisions), "decisions")
    (lab / "selected.json").write_text(json.dumps(rows))
    save(
        out / "manifest.csv",
        [
            {"file": k, "sha256": sha(lab / k)}
            for k in (
                "fields.csv",
                "picks.csv",
                "records.json",
                "plans.json",
                "checks.json",
                "selected.json",
            )
        ],
    )


if __name__ == "__main__":
    guard(*map(Path, sys.argv[1:]))
