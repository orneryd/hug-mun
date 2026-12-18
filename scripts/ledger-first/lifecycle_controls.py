"""Freeze text-only predictions before loading synthetic references."""

import json
import sys
from collections import Counter
from datetime import date
from itertools import product
from pathlib import Path

from clauses import csv_rows
from lifecycle import Calendar, check, reading
from lifecycle_roles import Roles, parsed_actor, prepare
from measure import save
from reader import load


def dates(x):
    if not x:
        return "-"
    if isinstance(x, int):
        return str(date.fromordinal(x).day)
    return ("~" if x.startswith("--") else "") + str(int(x[-2:]))


def grid():
    row = {
        "uid": "a",
        "scope": "session",
        "actor": "i",
        "subject": "exam",
        "decision": 1,
        "slot": "2024-03-02",
        "latest": 2,
        "tick": 2,
        "cancelled": False,
        "actual": "",
    }
    for flags, kind, value, n in product(
        product([False, True], repeat=7),
        ("move", "cancel", "occur"),
        ("", "2024-03-02", "2024-03-04"),
        [0, 1, 2],
    ):
        scope, actor, subject, old, when, later, closed = flags
        e = {
            "scope": "session" if scope else "other",
            "actor": "i" if actor else "mara",
            "subject": "exam" if subject else "meeting",
            "old": row["slot"] if old else "stale",
            "kind": kind,
            "value": value,
            "tick": 3 if later else 2,
            "atDay": 3 if when else 1,
        }
        yield {
            "edit": e,
            "rows": [row | {"uid": str(i), "cancelled": closed} for i in range(n)],
        }


def predict(notes, lab):
    edits = list(grid())
    links = [
        {"target": "a", "candidates": xs, "explicit": e, "roleOK": r, "scopeOK": s}
        for xs, e, r, s in product(
            [[], ["a"], ["a", "a"], ["b"], ["a", "b"]], range(2), range(2), range(2)
        )
    ]
    for link in links:
        for k in ("explicit", "roleOK", "scopeOK"):
            link[k] = bool(link[k])
    proposals = [
        {"names": xs, "context": a, "disputed": b}
        for xs, a, b in product([[], ["a"], ["a", "b"]], [True, False], [True, False])
    ]
    clock = []
    for j, c in enumerate(load(notes / "schedule.json"), 1):
        g = Calendar(str(j))
        for tick, text in enumerate(c["messages"], 1):
            g.add(tick, text)
        edits.extend(g.tests)
        for arm in ("first", "history"):
            cut = 1 if arm == "first" else c["at"]
            view = reading(g.events, g.events[0]["id"], cut) if g.events else None
            out = {
                k: "-" for k in ("decision", "slot", "actual", "cancelled", "changed")
            }
            if view:
                out = {
                    k: str(int(v)) if k == "cancelled" else dates(v)
                    for k, v in view.items()
                }
            clock.append({"id": j, "arm": arm, **out})
    save(lab / "clock.csv", clock)
    roles = []
    follow = []
    for j, c in enumerate(load(notes / "roles.json"), 1):
        g = Roles(str(j))
        reports = list(enumerate(c["messages"], 1))
        for tick, text in reports:
            g.add(tick, text, reports[: tick - 1])
        if j == 4:
            labels = {k: i for i, k in enumerate(g.nodes, 1)}
            example = {
                "nodes": [{"id": labels[k], **v} for k, v in g.nodes.items()],
                "edges": [
                    e | {"src": labels[e["src"]], "dst": labels[e["dst"]]}
                    for e in g.edges
                ],
            }
            (notes / "graph.json").write_text(json.dumps(example, indent=2) + "\n")
        out = {"id": j, "people": 0, "items": 0}
        for field, k in [("payer", "people"), ("item", "items")]:
            who, status = "-", "unknown"
            names = []
            if g.forms:
                entry = g.forms[0]
                who, status = g.read(entry, field, c["at"])
                names = g.labels(entry, field)
                early, tag = g.read(entry, field, entry["turn"])
                later = next(
                    (
                        x
                        for x in entry["changes"]
                        if x["turn"] > entry["turn"] and x["role"] == field
                    ),
                    None,
                )
                if later:
                    follow.append(
                        {
                            "id": j,
                            "role": field,
                            "guess": early,
                            "later": later["name"],
                            "result": "withheld"
                            if tag != "provisional"
                            else "agree"
                            if early == later["name"]
                            else "disagree",
                        }
                    )
            out[k] = len(names)
            out[field] = who if status == "explicit" else "-"
            out[field + "_view"] = who
            out[field + "_status"] = status
            out[field + "_nearest"] = (
                who if status == "explicit" else names[-1] if names else "-"
            )
        roles.append(out)
        links.extend(g.tests)
        proposals.extend(g.proposals)
    save(lab / "roles.csv", roles)
    save(notes / "followups.csv", follow)
    print("followup", Counter((r["role"], r["result"]) for r in follow))
    actors = []
    for j, messages in enumerate(load(notes / "context-inputs.json"), 1):
        info = prepare(list(enumerate(messages[:-1], 1)), messages[-1])
        out = {"id": j}
        if info:
            proposals.append(info["query"])
        for arm in ("raw", "nearest", "candidate"):
            out[arm] = parsed_actor(info, arm) if info else ""
        actors.append(out)
    save(lab / "context.csv", actors)
    check(edits, links, proposals)
    (notes / "lifecycle.txt").write_bytes((lab / "build/lifecycle.txt").read_bytes())
    print("checked", len(edits), len(links), len(proposals))


def score(notes, lab):
    gold = {r["id"]: r for r in csv_rows(notes / "schedule.csv")}
    clocks = []
    for r in csv_rows(lab / "clock.csv"):
        fields = ["decision", "slot", "actual", "cancelled", "changed"]
        wrong = [k for k in fields if gold[r["id"]][k] != r[k]]
        clocks.append(r | {"errors": " ".join(wrong)})
    assert len(clocks) == 56
    save(notes / "clock-results.csv", clocks)
    for arm in ("first", "history"):
        sub = [r for r in clocks if r["arm"] == arm]
        print(
            arm,
            sum(not r["errors"] for r in sub),
            Counter(k for r in sub for k in r["errors"].split()),
        )
    roles = []
    for r, g in zip(
        csv_rows(lab / "roles.csv"), csv_rows(notes / "roles.csv"), strict=True
    ):
        assert r["id"] == g["id"]
        roles.append(r | {"correct": int(all(r[k] == g[k] for k in g))})
    save(notes / "role-results.csv", roles)
    print("roles", sum(r["correct"] for r in roles), len(roles))
    print(
        "extra nearest",
        sum(
            r[k] == "-" and r[k + "_nearest"] != "-"
            for r in roles
            for k in ("payer", "item")
        ),
    )
    actors = []
    for r, g in zip(
        csv_rows(lab / "context.csv"),
        csv_rows(notes / "context-labels.csv"),
        strict=True,
    ):
        assert r["id"] == g["id"]
        actors.append(r | g)
    save(notes / "context-results.csv", actors)
    for arm in ("raw", "nearest", "candidate"):
        print(
            arm,
            Counter(
                "withheld"
                if r[arm] in ("", "he", "she")
                else "right"
                if r[arm] == r["referent"]
                else "wrong"
                for r in actors
            ),
        )


if __name__ == "__main__":
    {"predict": predict, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
