"""Build a civil-day chain for each reader window and check both selected endpoints."""

import json
import sys
from pathlib import Path

from agreement_cypher import write_batches
from choice_chain import chain, distance
from choice_gate import encode, pair
from choice_reader import LETTERS, size
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import digest
from report_answers import READERS, prepare


def calendar(s, notes, lab, study, readers):
    ledger = {}
    rows = []
    ids = {}
    for n, arm, bank, _, _, _ in prepare(s, notes, lab, study, readers):
        scope = f"{n}-{arm}"
        ledger[scope] = {"bank": bank}
        for i, x in enumerate(bank):
            uid = len(rows) + 1
            ids[scope, i] = uid
            rows.append(
                {
                    "id": uid,
                    "scope": scope,
                    "turn": x["turn"],
                    "lo": x["start"],
                    "hi": x["end"],
                }
            )
    with DB(lab / "probe", lab / "calendar.log") as db:
        db.run(
            "CREATE CONSTRAINT assertion_id FOR (a:Assertion) REQUIRE a.uid IS NODE KEY"
        )
        write_batches(
            db,
            """UNWIND $batch AS x
        CREATE (:Assertion {uid:x.id,scope:x.scope,source:x.turn,lo:x.lo,hi:x.hi})""",
            rows,
        )
        data = db.run("MATCH (a:Assertion) RETURN a.uid,a.scope,a.source,a.lo,a.hi")
        assert sorted(data) == [list(r.values()) for r in rows]
        chain(db, lab, ledger)
    links = {int(r["assertion"]): int(r["day"]) for r in csv_rows(lab / "dated.csv")}
    edges = {
        int(r["left"]): (r["scope"], int(r["right"]), int(r["days"]))
        for r in csv_rows(lab / "arcs.csv")
    }
    return ids, links, edges


def choose(bank, targets, indices, scope, graph):
    ids, links, edges = graph
    (a, left), (b, right) = [
        encode(bank, i, t) for i, t in zip(indices, targets, strict=True)
    ]
    raw = pair(a, b, False)
    strict = pair(a, b, True)
    if raw is not None:
        nodes = [links[ids[scope, i]] for i in indices]
        walked = distance(edges, scope, *nodes)
        assert raw == walked
        raw = walked
        if strict is not None:
            strict = walked
    return [a, b], {
        "a": a["pick"],
        "b": b["pick"],
        "left": left,
        "right": right,
        "calendar": "U" if raw is None else str(raw),
        "strict": "U" if strict is None else str(strict),
    }


def freeze(s, notes, lab, study="temporal-event-spans", readers=READERS):
    choices = {
        (r["name"], r["arm"], int(r["side"])): r for r in csv_rows(lab / "reader.csv")
    }
    assert len(choices) == 800
    graph = calendar(s, notes, lab, study, readers)
    data = {
        "pairs": [],
        "reports": [
            [int(r["local"]), int(r["deterministic"])]
            for r in csv_rows(lab / "reports.csv")
        ],
    }
    results = []
    for n, arm, bank, targets, lists, prompts in prepare(s, notes, lab, study, readers):
        picks = []
        for k, (seq, p) in enumerate(zip(lists, prompts, strict=True)):
            r = choices.pop((n, arm, k))
            assert digest(p) == r["request"] and size(p) == int(r["chars"])
            c = r["choice"]
            assert c in ("U", "invalid") or len(c) == 1 and c in LETTERS[: len(seq)]
            picks.append(seq[LETTERS.index(c)] if c not in ("U", "invalid") else -1)
        for method, indices in (
            ("first", [x[0] if x else -1 for x in lists]),
            ("qwen", picks),
        ):
            pairdata, row = choose(bank, targets, indices, f"{n}-{arm}", graph)
            data["pairs"].append(pairdata)
            results.append({"name": n, "arm": arm, "method": method, **row})
    assert len(results) == 800 and not choices
    (lab / "batch.json").write_text(json.dumps(data))
    save(lab / "answer-decisions.csv", results)
    save(
        lab / "answer-seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "reader.csv",
                "answer-decisions.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "reports.csv",
            )
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
