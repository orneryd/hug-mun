"""Admit only two independently selected, locally eligible complete dates."""

import json
import re
import sys
from datetime import date
from pathlib import Path

from activity_fields import PATTERNS, maneuver
from choice_chain import distance
from choice_reader import LETTERS, payload, prepare, size
from clauses import csv_rows
from measure import save, sha
from reader import digest, load
from witness_gate import role

ARMS = ("first", "qwen")


def check(item, target):
    if not item:
        return "absent"
    if len(item["dates"]) != 1:
        return "multiple"
    if not item["dates"][0][0]:
        return "year"
    if item["blocked"]:
        return "uncertain"
    if not target or item["role"] != role(target):
        return "role"
    return "accepted"


def encode(bank, index, target):
    item = bank[index] if index >= 0 else None
    reason = check(item, target)
    stamp = None
    if reason in ("uncertain", "role", "accepted"):
        stamp = date(*item["dates"][0][:3]).toordinal()
    return {"pick": index + 1, "tick": stamp, "ok": reason == "accepted"}, reason


def pair(a, b, strict):
    if not a["pick"] or not b["pick"] or a["pick"] == b["pick"]:
        return None
    if not (a["tick"] and b["tick"]) or (strict and not (a["ok"] and b["ok"])):
        return None
    return abs(a["tick"] - b["tick"])


def code(text):
    value = maneuver(text)
    return next((i for i, pat in enumerate(PATTERNS, 1) if re.fullmatch(pat, value)), 0)


def freeze(s, notes, lab, inputs_for=prepare, extra=()):
    assert digest(load(lab / "ledger.json")) == csv_rows(lab / "graph.csv")[0]["ledger"]
    choices = {(r["name"], int(r["side"])): r for r in csv_rows(lab / "choices.csv")}
    assert len(choices) == 420
    edges = {
        int(r["left"]): (r["scope"], int(r["right"]), int(r["days"]))
        for r in csv_rows(lab / "arcs.csv")
    }
    links = {int(r["assertion"]): int(r["day"]) for r in csv_rows(lab / "dated.csv")}
    keys = {
        (scope, x["turn"], x["start"]): i
        for i, (scope, x) in enumerate(
            (
                (scope, x)
                for scope, g in load(lab / "ledger.json").items()
                for items in g.values()
                for x in items
            ),
            1,
        )
    }
    controls = []
    decisions = []
    batch = {"pairs": [], "reports": []}
    for n, q, targets, bank, lists in inputs_for(s, notes, lab):
        selected = []
        total = 0
        for i, (target, ids) in enumerate(zip(targets, lists, strict=True)):
            r = choices.pop((n, i))
            p = payload(q, target, [bank[j] for j in ids], not q)
            assert digest(p) == r["request"] and size(p) == int(r["chars"])
            total += size(p)
            c = r["choice"]
            selected.append(
                ids[LETTERS.index(c)] if c in LETTERS and len(c) == 1 else -1
            )
        assert total <= 16000
        if not q:
            i = selected[0]
            local = code(bank[i]["text"]) if i >= 0 else 0
            full = code(
                next(
                    r["text"]
                    for r in csv_rows(notes / "temporal-agreement/reports.csv")
                    if r["id"] == n
                )
            )
            accepted = local if local == full else 0
            batch["reports"].append([local, full])
            controls.append(
                {
                    "report": n,
                    "pick": i + 1,
                    "deterministic": full,
                    "local": local,
                    "qwen": accepted,
                }
            )
            continue
        for arm, indices in zip(
            ARMS, ([l[0] if l else -1 for l in lists], selected), strict=True
        ):
            (a, x), (b, y) = [
                encode(bank, i, t) for i, t in zip(indices, targets, strict=True)
            ]
            batch["pairs"].append([a, b])
            raw = pair(a, b, False)
            strict = pair(a, b, True)
            if raw is not None:
                scope = n.rsplit("-", 1)[0]
                ticks = [
                    links[keys[scope, bank[j]["turn"], bank[j]["start"]]]
                    for j in indices
                ]
                walked = distance(edges, scope, *ticks)
                assert raw == walked
                raw = walked
                if strict is not None:
                    strict = walked
            decisions.append(
                {
                    "name": n,
                    "arm": arm,
                    "a": a["pick"],
                    "b": b["pick"],
                    "left": x,
                    "right": y,
                    "collision": int(a["pick"] != 0 and a["pick"] == b["pick"]),
                    "calendar": "U" if raw is None else str(raw),
                    "strict": "U" if strict is None else str(strict),
                }
            )
    assert not choices and len(decisions) == 400 and len(controls) == 20
    (lab / "batch.json").write_text(json.dumps(batch))
    save(lab / "decisions.csv", decisions)
    save(lab / "reports.csv", controls)
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "inventory.csv",
                "graph.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "choices.csv",
                "decisions.csv",
                "reports.csv",
                *extra,
            )
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
