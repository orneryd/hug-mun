"""Executable selection guard. Do not read scorer labels here."""

import json
import sys
from pathlib import Path

from attach_select import ARMS
from axes_trial import excerpt
from clauses import csv_rows
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load

EMPTY = {
    "uid": 0,
    "scope": "",
    "turn": 0,
    "kind": "",
    "action": "",
    "year": 0,
    "month": 0,
    "day": 0,
}


def candidate(q, m):
    if (
        m["scope"] != q["scope"]
        or not m["visible"]
        or m["turn"] not in q["ranked"]
        or m["uid"] not in q["offered"]
    ):
        return 0
    if q["structured"] and (not m["action"] or m["kind"] not in ("O", "P", "D")):
        return 0
    return m["uid"]


def keep(q, m, rival):
    uid = candidate(q, m)
    if not uid or uid == rival:
        return [0, ["", []]]
    return [
        uid,
        [m["kind"] if q["structured"] else "lead", [m["year"], m["month"], m["day"]]],
    ]


def pick(plan, codes):
    chosen = []
    for h, options in plan:
        reply = codes[h] if h else ""
        indexes = reply.split("|") if reply else []
        if len(indexes) != len(options):
            indexes = ["0"] * len(options)
        for i, ids in zip(indexes, options, strict=True):
            uid = ids[int(i) - 1] if 1 <= int(i) <= len(ids) else 0
            chosen.append((uid, ids))
    return chosen or [(0, []), (0, [])]


def guard(part, prev, lab, out):
    rows = load(part / "predictions.json")
    plans = load(lab / "choices.json")
    packets = load(prev / "split/packets.json")
    records = {r["uid"]: r for r in load(lab / "mentions.json")}
    codes = {r["request"]: r["code"] for r in csv_rows(lab / "picks.csv")}
    tests = []
    answers = []
    predictions = []
    for row in rows:
        name = row["name"]
        packet = packets[name]
        assert (
            digest(packet) == row["reader"]
            and digest(packet["evidence"]) == row["packet"]
        )
        result = {"name": name, "reader": row["reader"], "packet": row["packet"]}
        for arm in ARMS:
            pair = []
            for s, (uid, ids) in zip(
                row["sides"], pick(plans[name][arm], codes), strict=True
            ):
                ranks = s["views"]["hybrid"]
                assert len(ranks) <= 24 and len(ranks) == len(set(ranks))
                q = {
                    "scope": name.rsplit("-", 1)[0],
                    "ranked": ranks,
                    "offered": ids,
                    "structured": arm != "window",
                }
                source = records[uid] if uid else EMPTY
                m = {k: source[k] for k in EMPTY}
                m["visible"] = bool(
                    uid
                    and source["text"]
                    and source["text"] in excerpt(packet["evidence"], source["turn"])
                )
                pair.append((q, m))
            candidates = [candidate(q, m) for q, m in pair]
            choices = []
            for (q, m), rival in zip(pair, reversed(candidates), strict=True):
                test = {"q": q, "m": m, "rival": rival}
                decision = keep(**test)
                tests.append(test)
                answers.append(decision)
                uid, (role, date) = decision
                choices.append(
                    {
                        "uid": uid,
                        "turn": m["turn"] if uid else 0,
                        "role": role,
                        "date": date,
                        "offered": len(q["offered"]),
                        "collision": bool(rival and rival == m["uid"]),
                    }
                )
            result[arm] = choices
        for baseline in ("hybrid", "details"):
            result[baseline] = [
                s["views"][baseline][0] if s["views"][baseline] else 0
                for s in row["sides"]
            ]
        predictions.append(result)
    assert len(tests) == 1200 and len(predictions) == 200
    assert proof("DateAttachment", tests) == answers
    print("Lean decisions", len(tests))
    (lab / "selected.json").write_text(json.dumps(predictions))
    save(
        out / "manifest.csv",
        [
            {"file": key, "sha256": sha(lab / key)}
            for key in (
                "attachments.csv",
                "picks.csv",
                "mentions.json",
                "choices.json",
                "selected.json",
            )
        ],
    )


if __name__ == "__main__":
    guard(*map(Path, sys.argv[1:]))
