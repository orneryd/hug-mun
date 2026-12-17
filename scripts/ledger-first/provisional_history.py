"""Synthetic interventions only. Never feed these attestations into retrieval."""

import json
import subprocess
import sys
from pathlib import Path

from clauses import csv_rows
from measure import save
from minimum_evidence import field, item, mention
from provisional import audit, edit, graph, revision
from reader import digest, load


def certify(track, n, key):
    reg = track["registry"]
    src = reg["sources"][n]
    common = {k: reg[k] for k in ("scope", "owner", "kind")}
    inventory = [item(k, **common) for k in ("A", "B")]
    proof = mention(
        inventory, [field("id", key)], source=src["id"], day=src["day"], **common
    )
    return edit(src["id"], key, proof)


def intervene(track):
    clock = track["revisions"][-1]["recorded"]
    day = track["registry"]["sources"][1]["day"]
    a, b = certify(track, 0, "A"), certify(track, 1, "A")
    corrected = certify(track, 1, "B")
    changes = [
        revision(clock + 1, [a, b], "synthetic resolution"),
        revision(
            clock + 2, [corrected], "synthetic separation", start=day, stop=day + 2
        ),
        revision(clock + 3, [b], "synthetic restoration", start=day, stop=day + 2),
    ]
    windows = [
        [day, clock],
        [day, clock + 1],
        [day, clock + 2],
        [day + 1, clock + 2],
        [day + 2, clock + 2],
        [day - 1, clock + 2],
        [day, clock + 3],
    ]
    return dict(track, revisions=track["revisions"] + changes, windows=windows)


def check(gate, track):
    changed = intervene(track)
    base = dict(track, windows=changed["windows"][:1])
    before, after, replay = gate(
        [base, changed, dict(changed, revisions=changed["revisions"] * 2)]
    )
    audit(base, before)
    audit(changed, after)
    assert before["views"][0] == after["views"][0] and replay == after
    states = after["views"]
    assert all(v[2:] == states[0][2:] for v in states)
    assert all(
        v[0] == {"key": "A", "named": True} and v[1] == {"key": key, "named": True}
        for v, key in zip(states[1:], "ABBAAA", strict=True)
    )
    return states


def project(chain, scope, ids, quotes, targets):
    messages = {}
    for k, q, t in zip(ids, quotes, targets, strict=True):
        turn, offset = map(int, k[1:].split("."))
        messages.setdefault(turn, []).append(
            {"offset": offset, "stop": offset + len(q), "quote": q, "topic": digest(t)}
        )
    data = {
        "scope": scope,
        "messages": [{"turn": k, "events": v} for k, v in messages.items()],
    }
    result = subprocess.run(
        [str(chain)],
        input=json.dumps(data) + "\n" + json.dumps(ids) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    counts, rows = map(json.loads, result.stdout.splitlines())
    x, y = ids
    linked = targets[0] == targets[1]
    assert counts.get("NEXT_MENTION", 0) == int(linked)
    assert rows[x]["Later"] == (y if linked else "") and rows[y]["Earlier"] == (
        x if linked else ""
    )
    assert [rows[k]["Quote"] for k in ids] == quotes
    return int(linked)


def run(work, root, out):
    counts = {r["key"]: int(r["tracks"]) for r in csv_rows(out / "stores.csv")}
    rows = []
    with graph() as gate:
        for folder in sorted((work / "stores").iterdir()):
            tracks = load(folder / "revisions.json")
            assert len(tracks) == counts.pop(folder.name)
            if not tracks:
                rows.append(
                    {
                        "key": folder.name,
                        "status": "no_pair",
                        "source_sha": "",
                        "views_sha": "",
                        "original": "",
                        "resolved": "",
                        "separated": "",
                        "restored": "",
                    }
                )
                continue
            track = tracks[0]
            scope = folder.name
            states = check(gate, track)
            sources = track["registry"]["sources"][:2]
            ids = [s["id"] for s in sources]
            msgs = dict(load(root / "inputs" / (scope + ".json")))
            with (root / "parsed" / (scope + ".jsonl")).open() as lines:
                records = [json.loads(next(lines)) for _ in range(sources[1]["day"])]
            pair = [records[s["day"] - 1] for s in sources]
            quotes = [msgs[r["src"]][r["start"] : r["stop"]] for r in pair]
            for s, text in zip(sources, quotes, strict=True):
                assert s["digest"] == digest([scope, s["id"], text])
            links = [
                project(work / "chain", scope, ids, quotes, states[i][:2])
                for i in (0, 1, 2, 6)
            ]
            assert links[1:] == [1, 0, 1]
            rows.append(
                {
                    "key": scope,
                    "status": "synthetic",
                    "source_sha": digest(sources),
                    "views_sha": digest(states),
                    "original": links[0],
                    "resolved": links[1],
                    "separated": links[2],
                    "restored": links[3],
                }
            )
    assert len(rows) == 100 and not counts
    save(out / "synthetic.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
