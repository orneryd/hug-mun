"""Build scoped action records and a small traversal index without query features."""

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import NOTES, csv_rows
from dual_graph import gate
from measure import save, sha
from reader import load


def proposal(a, b, kind, apart, unique):
    return {
        "scope": a["scope"],
        "other": b["scope"],
        "source": a["source"],
        "target": b["source"],
        "turn": a["recorded"],
        "reported": b["recorded"],
        "subject": a["subject"],
        "participant": b["subject"],
        "kind": kind,
        "happened": a["occurrence"] == "happened",
        "denied": b["occurrence"] == "denied",
        "apart": apart,
        "uniqueOwner": unique,
    }


def assemble(events, relations, apply):
    reports = []
    last = {}
    for k, a in sorted(
        events.items(), key=lambda x: (x[1]["recorded"], x[1]["offset"])
    ):
        if a["subject"] and a["occurrence"] == "happened":
            key = a["scope"], a["subject"]
            prev = last.get(key)
            if prev and events[prev]["recorded"] < a["recorded"]:
                reports.append((prev, k))
            last[key] = k
    degree = Counter(y for x, y, kind, apart in relations)
    roots = {x for x, _, _, _ in relations}
    checks = [
        proposal(events[x], events[y], kind, apart, degree[y] == 1 and y not in roots)
        for x, y, kind, apart in relations
    ]
    owner = {}
    for (x, y, kind, _), yes in zip(
        relations, apply(checks) if checks else [], strict=True
    ):
        if yes:
            owner[y] = x
            events[x]["facets"].append([kind, y])
    return {
        "reports": reports,
        "owner": owner,
        "numeric": [k for k, a in events.items() if a["numeric"]],
    }


def ingest(root, oc, entities, lab, out):
    links = defaultdict(list)
    for r in csv_rows(NOTES / "relations" / "links.csv"):
        for k in r["types"].split("|"):
            if k in {"CAUSED", "RESULTED_IN"}:
                links[r["key"]].append((r["left"], r["right"], k, r["apart"] == "True"))
    assert sum(map(len, links.values())) == 91
    seals = {
        r["scope"]: r["source"] for r in csv_rows(NOTES / "entity-first" / "stores.csv")
    }
    results = []
    with gate("shared") as apply:
        for row in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
            scope = row["key"]
            path = entities / "inputs" / (scope + ".json")
            parsed = root / "parsed" / (scope + ".jsonl")
            source = root / "inputs" / (scope + ".json")
            assert (
                sha(path) == seals.pop(scope)
                and sha(parsed) == row["hash"]
                and sha(source) == row["input_sha"]
            )
            # Only these two fields participate. No query or vector is indexed here.
            obj = load(path)
            assert obj["scope"] == scope
            topics = {
                f"e{m['turn']}.{ev['offset']}": ev
                for m in obj["messages"]
                for ev in m["events"]
            }
            dates = defaultdict(list)
            for r in obj["reports"]:
                assert r["subject"] == topics[r["source"]]["occurred"]
                dates[r["source"]].append((r["field"], r["since"]))
            del obj
            messages = dict(load(source))
            records = {}
            occurrences = oc / "occur" / "stores" / scope / "events.jsonl.gz"
            with gzip.open(occurrences, "rt") as stream, parsed.open() as clauses:
                for line, raw in zip(stream, clauses, strict=True):
                    obs, decision = json.loads(line)
                    a = json.loads(raw)
                    k = obs["source"]
                    assert (
                        k == "e" + a["key"]
                        and k not in records
                        and len(records) + 1 == obs["recorded"]
                    )
                    quote = messages[a["src"]][a["start"] : a["stop"]]
                    topic = topics.pop(k, None)
                    if topic:
                        assert (
                            topic["quote"] == quote
                            and decision["occurrence"] == "happened"
                        )
                    subject = topic["occurred"] if topic else ""
                    transition = bool(
                        subject
                        and decision["occurrence"] == "happened"
                        and decision["impact"] == "changed"
                    )
                    records[k] = dict(
                        scope=scope,
                        source=k,
                        seq=obs["recorded"],
                        recorded=a["src"],
                        offset=a["start"],
                        stop=a["stop"],
                        subject=subject,
                        actor=a["actor"],
                        action=a["action"],
                        target=a["target"],
                        dates=dates.pop(k, []),
                        intent=obs["cues"]["intent"],
                        attempted=obs["cues"]["attempted"],
                        **decision,
                        candidateChange=transition,
                        numeric=bool(re.search(r"\d", quote)),
                        facets=[],
                    )
            assert not topics and not dates and len(records) == int(row["rows"])
            index = assemble(records, links[scope], apply)
            data = lab / "stores" / (scope + ".json.gz")
            with data.open("wb") as f:
                f.write(
                    gzip.compress(
                        json.dumps(records, separators=(",", ":")).encode(),
                        compresslevel=2,
                        mtime=0,
                    )
                )
            small = lab / "stores" / (scope + ".json")
            small.write_text(json.dumps(index, separators=(",", ":")))
            counts = Counter(kind for a in records.values() for kind, k in a["facets"])
            results.append(
                {
                    "scope": scope,
                    "clauses": len(records),
                    "happened": sum(
                        a["occurrence"] == "happened" for a in records.values()
                    ),
                    "subjects": sum(bool(a["subject"]) for a in records.values()),
                    "dated": sum(bool(a["dates"]) for a in records.values()),
                    "changes": sum(a["candidateChange"] for a in records.values()),
                    "reports": len(index["reports"]),
                    "proposed": len(links[scope]),
                    "caused": counts["CAUSED"],
                    "resulted": counts["RESULTED_IN"],
                    "occurrence_sha": sha(occurrences),
                    "records_sha": sha(data),
                    "index_sha": sha(small),
                }
            )
            print(scope, flush=True)
    assert not seals and len(results) == 100
    save(out / "stores.csv", results)


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
