"""Deterministic trusted single-writer controls, distinct from noisy text."""

import json
import sys
from pathlib import Path

from client import DB, query


def apply(db, op, **p):
    for k in ("id", "scope", "subject", "field", "value"):
        if not isinstance(p.get(k), str) or not p[k].strip():
            raise ValueError(k)
    numeric = ["src", "oldSource" if op == "correct" else "tick"]
    for k in numeric:
        if type(p.get(k)) is not int:
            raise ValueError(k)
    if op != "initial" and not p.get("expected"):
        raise ValueError("expected")
    if op not in ("initial", "append", "correct"):
        raise ValueError(op)
    if db.run("MATCH (e:Event {id:$id}) RETURN e.id", {"id": p["id"]}):
        return False
    return db.run(query(op), p) == [[p["id"]]]


def trial(db):
    db.schema()
    checks = []

    def check(name, got, want):
        assert got == want, (name, got, want)
        checks.append(name)

    online = sorted(row[1] for row in db.run("SHOW INDEXES") if row[2] == "ONLINE")
    check(
        "indexes_online",
        set(online)
        >= {"event_id", "stream", "event_source", "observation_topic", "event_terms"},
        True,
    )
    track = {"scope": "owner1", "subject": "bike1", "field": "condition"}
    first = dict(**track, id="a1", value="broken", src=1, tick=10)
    check("initial", apply(db, "initial", **first), True)
    check("before_first", db.run(query("at"), dict(track, tick=9)), [])
    check("first", db.run(query("at"), first), [["broken", 1]])
    db.send({"mark": "original"})
    for key, params in [
        ("b1", {"subject": "bike2", "value": "fixed"}),
        ("c1", {"scope": "owner2", "value": "new"}),
        ("d1", {"field": "color", "value": "green"}),
        ("e1", {"subject": "case1", "field": "priority", "value": "deferred"}),
    ]:
        other = dict(first, **params, id=key)
        check("independent_" + key, apply(db, "initial", **other), True)
        check("read_" + key, db.run(query("at"), other), [[other["value"], 1]])

    def reject(name, template, p):
        try:
            db.run(query(template), p)
        except ValueError as e:
            print(name, str(e)[:180])
            checks.append(name)
            return
        raise AssertionError(name)

    reject("duplicate", "initial", dict(first, subject="other"))
    reject("overlap", "initial", dict(first, id="other", tick=12))
    reject("missing_value", "initial", dict(first, id="bad", subject="bad", value=None))
    for field in ("scope", "field", "subject", "id", "src", "tick", "value"):
        try:
            apply(db, "initial", **dict(first, **{field: None}))
        except ValueError as e:
            check("required_" + field, str(e), field)
        else:
            raise AssertionError(field)
    second = dict(first, id="a2", tick=20, src=2, value="under repair", expected="a1")
    check("append", apply(db, "append", **second), True)
    check("replay", apply(db, "append", **second), False)
    check(
        "key_reuse",
        apply(db, "append", **dict(second, id="b1", expected="a2", tick=21)),
        False,
    )
    check("stale", apply(db, "append", **dict(second, id="other", tick=22)), False)
    for tick in (19, 20):
        check(
            f"late_or_equal_{tick}",
            apply(db, "append", **dict(second, id="bad", tick=tick, expected="a2")),
            False,
        )
    check("left", db.run(query("at"), dict(track, tick=19)), [["broken", 1]])
    check("right", db.run(query("at"), second), [["under repair", 2]])
    check(
        "prior_report",
        db.run(query("recorded"), second, asof="original"),
        [[{"value": "broken", "src": 1}]],
    )
    for i, val in enumerate(["fixed", "under repair", "repaired"], 3):
        check(
            f"transition_{i}",
            apply(
                db,
                "append",
                **dict(
                    first,
                    id=f"a{i}",
                    expected=f"a{i - 1}",
                    tick=i * 10,
                    value=val,
                    src=i,
                ),
            ),
            True,
        )
    check("duration", db.run(query("duration"), second), [[2, 20]])
    check(
        "chain",
        db.run(
            "MATCH (v:Version)-[:SUPERSEDES]->(old:Version) RETURN v.id,old.id ORDER BY v.id"
        ),
        [[f"a{i}", f"a{i - 1}"] for i in range(2, 6)],
    )
    db.send({"mark": "before_edit"})
    correction = dict(
        track, id="rev", expected="a1", src=6, oldSource=1, value="damaged"
    )
    check("correction", apply(db, "correct", **correction), True)
    check(
        "conflicting_correction",
        apply(db, "correct", **dict(correction, id="rev2", src=7)),
        False,
    )
    check(
        "correction_ledger",
        db.run(
            "MATCH (c:Correction)-[:CORRECTS]->(v:Version) RETURN c.prior,c.priorSource,c.replacement,v.id"
        ),
        [["broken", 1, "damaged", "a1"]],
    )
    check(
        "old_knowledge",
        db.run(query("recorded"), first, asof="before_edit"),
        [[{"value": "broken", "src": 1}]],
    )
    check("revised_knowledge", db.run(query("at"), first), [["damaged", 6]])
    check("latest", db.run(query("at"), dict(track, tick=120)), [["repaired", 5]])
    history = db.run(query("history"), track)
    check(
        "history",
        history,
        [
            [10, 20, "damaged", 6],
            [20, 30, "under repair", 2],
            [30, 40, "fixed", 3],
            [40, 50, "under repair", 4],
            [50, None, "repaired", 5],
        ],
    )
    return {"passed": checks, "online": online, "example": history}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with DB(root / "probe", root / "structured.log") as db:
        out = trial(db)
    print(len(out["passed"]))
    Path(sys.argv[2]).write_text(json.dumps(out, indent=2) + "\n")
