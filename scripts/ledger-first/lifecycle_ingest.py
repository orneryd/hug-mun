"""Materialize independent timelines and reversible readings before opening questions."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from compound_schedule import appointments
from joint_refs import QUESTION
from leads_luna import write
from lifecycle import CUE, Calendar, check, extract
from lifecycle_roles import PRONOUN, Roles, parsed_actor, prepare, preview
from measure import save, sha
from provenance_ingest import contexts
from reader import digest, load

RELATED = re.compile(r"\b(?:paid for|by she|by he|was for)\b", re.IGNORECASE)


def build(scope, raw, ledger):
    cal = Calendar(scope)
    graph = Roles(scope)
    annotations = []
    counts = Counter()
    extra = defaultdict(list)
    for entry in ledger:
        t = entry["turn"]
        for a in appointments(scope, t, raw[t], entry["lo"], entry["hi"]):
            extra[t].append(a)
    previous = []
    for t, text in sorted(raw.items()):
        if PRONOUN.search(text) or CUE.search(text) or RELATED.search(text):
            for start, stop, body in contexts(text):
                follow = QUESTION.search(body) if body.endswith("?") else None
                if follow:
                    body = body[: follow.start()].strip()
                if CUE.search(body):
                    cal.add(t, body)
                if RELATED.search(body):
                    graph.add(t, body, previous)
                if PRONOUN.search(body):
                    counts["mentions"] += 1
                    info = prepare(previous, body)
                    if info:
                        counts["eligible"] += 1
                        if info["nearest"]:
                            actors = {
                                arm: parsed_actor(info, arm) for arm in info["rewrites"]
                            }
                            view = preview(cal, t, info)
                            counts["previews"] += int(bool(view))
                            annotations.append(
                                info
                                | {"preview": view}
                                | {
                                    "turn": t,
                                    "source": digest([scope, t, start, stop, body]),
                                    "actors": actors,
                                }
                            )
                            for key in ("nearest", "candidate"):
                                counts[key] += int(bool(info[key]))
                                counts[key + "_parsed"] += int(
                                    bool(info[key]) and actors[key] == info[key]
                                )
        for a in extra[t]:
            data = extract("I " + a["phrase"])
            if data and data[0] == "book":
                cal.add(t, a["evidence"], data)
        previous = (previous + [(t, text)])[-2:]
    for event in cal.events:
        counts[event["kind"]] += 1
        if event["state"] and event["kind"] != "book":
            counts["revised"] += 1
    counts["payments"] = len(graph.forms)
    return (
        counts,
        {
            "events": cal.events,
            "annotations": annotations,
            "nodes": graph.nodes,
            "edges": graph.edges,
            "forms": graph.forms,
        },
        cal.tests,
        graph.tests,
    )


def run(f, prior, lab, notes):
    hashes = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-assertions/hashes.csv")
    }
    assert sha(prior / "inventory.csv") == hashes["inventory.csv"]
    saved = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes.parent / "temporal-compounds/revised/inventory.csv")
    }
    rows = []
    edits = []
    links = []
    proposals = []
    folder = lab / "store"
    folder.mkdir(exist_ok=True)
    totals = Counter()
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        src = f / "inputs" / (scope + ".json")
        actions = lab / "base/actions" / src.name
        assert sha(src) == inv["input"] and sha(actions) == saved[scope]
        counts, data, batch, requests = build(
            scope, dict(load(src)), load(actions)["ledger"]
        )
        path = folder / src.name
        write(path, data)
        totals.update(counts)
        edits.extend(batch)
        links.extend(requests)
        proposals.extend(a["query"] for a in data["annotations"])
        keys = [
            "mentions",
            "eligible",
            "nearest",
            "nearest_parsed",
            "candidate",
            "candidate_parsed",
            "previews",
            "payments",
            "book",
            "move",
            "occur",
            "cancel",
            "revised",
        ]
        rows.append({"scope": scope, **{k: counts[k] for k in keys}, "sha": sha(path)})
    assert len(rows) == 100
    print(totals, len(edits), len(links), len(proposals), flush=True)
    check(edits, links, proposals)
    save(notes / "inventory.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
