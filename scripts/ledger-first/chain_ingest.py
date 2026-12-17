"""Ingest one scope before accepting any seed IDs. Validate returned edges independently."""

import hashlib
import itertools
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from clauses import NOTES, csv_rows, observed
from reader import digest

EMPTY = {
    "i",
    "me",
    "my",
    "mine",
    "you",
    "yours",
    "he",
    "him",
    "her",
    "she",
    "it",
    "its",
    "we",
    "us",
    "our",
    "them",
    "they",
    "their",
    "this",
    "that",
    "these",
    "those",
    "something",
    "anything",
    "nothing",
    "what",
    "who",
    "which",
    "where",
    "here",
    "there",
}


def topic(s):
    words = re.findall(r"[^\W_]+", s.casefold())
    return " ".join(words) if words and not all(w in EMPTY for w in words) else ""


def key(t, o):
    return f"e{t}.{o}"


def build(scope, msgs, records, tracks=None):
    grouped = defaultdict(list)
    lookup = {}
    topics = defaultdict(list)
    expect = Counter()
    last = (0, -1)
    stop = 0
    for raw in records:
        t, o = raw["src"], raw["start"]
        if (
            t not in msgs
            or (t, o) <= last
            or (last[0] == t and o < stop)
            or not (0 <= o < raw["stop"] <= len(msgs[t]))
        ):
            raise ValueError("unordered or overlapping source")
        last, stop = (t, o), raw["stop"]
        r = observed(scope, raw, msgs[t])
        quote = msgs[t][o:stop]
        item = {
            k: r[k] for k in ("actor", "action", "target", "numbers", "mode", "stop")
        }
        item.update(offset=o, quote=quote, topic=topic(r["target"]))
        k = key(t, o)
        if tracks is not None:
            item["topic"] = tracks.get(k, "")
        if item["topic"]:
            topics[item["topic"]].append(k)
        lookup[k] = {
            "ID": k,
            "Turn": t,
            "Offset": o,
            "Quote": quote,
            "Previous": "",
            "Next": "",
            "Earlier": "",
            "Later": "",
        }
        grouped[t].append(item)

    def track(ids, before, after, kind):
        for a, b in itertools.pairwise(ids):
            lookup[a][after] = b
            lookup[b][before] = a
            expect[kind] += 1

    for ids in topics.values():
        track(ids, "Earlier", "Later", "NEXT_MENTION")
    for t, events in grouped.items():
        track([key(t, r["offset"]) for r in events], "Previous", "Next", "NEXT")
    for kind in ("Observation", "Clause", "SUPPORTED_BY", "PART_OF"):
        expect[kind] = len(records)
    expect["Message"] = len(msgs)
    expect["NEXT_REPORT"] = len(msgs) - 1
    return (
        {
            "scope": scope,
            "messages": [{"turn": t, "events": grouped[t]} for t in sorted(msgs)],
        },
        lookup,
        expect,
    )


def run(root, work, meta, policy=None, enrich=None):
    scope = meta["key"]
    folder = work / "stores" / scope
    folder.mkdir(exist_ok=True)
    dest = folder / "paths.json"
    if dest.exists():
        if policy is not None:
            raise FileExistsError(dest)
        return scope, "cached"

    def checked(path, field):
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == meta[field]
        return raw

    msgs = dict(json.loads(checked(root / "inputs" / (scope + ".json"), "input_sha")))
    records = [
        json.loads(line)
        for line in checked(root / "parsed" / (scope + ".jsonl"), "hash").splitlines()
    ]
    assert len(msgs) == int(meta["sources"]) and len(records) == int(meta["rows"])
    tracks = policy(scope, msgs, records, folder) if policy else None
    graph, lookup, expected = build(scope, msgs, records, tracks)
    probes = enrich(scope, graph, lookup, expected) if enrich else set()
    del records
    with (
        (folder / "db.log").open("w") as log,
        subprocess.Popen(
            [str(work / "chain")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
        ) as proc,
    ):

        def exchange(request):
            proc.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
            proc.stdin.flush()
            reply = proc.stdout.readline()
            if not reply:
                raise RuntimeError("store failed: " + scope)
            return json.loads(reply)

        counts = exchange(graph)
        assert Counter(counts) == expected, (scope, counts, expected)
        manifest = {
            "scope": scope,
            "source": meta["hash"],
            "graph": digest(graph),
            "counts": counts,
        }
        (folder / "sealed.json").write_text(json.dumps(manifest))
        del graph
        # Database ingest is complete. Use the fixed control retrieval, with no question or gold text.
        results = json.loads(
            checked(root / "runs" / scope / "result.json", "reads_sha")
        )
        seeds = sorted({key(row[0], row[1]) for item in results for row in item["96"]})
        paths = exchange(seeds)
        others = sorted(
            {
                row[f]
                for row in paths.values()
                for f in ("Previous", "Next", "Earlier", "Later")
                if row[f]
            }
            - set(seeds)
        )
        paths.update(exchange(others))
        if probes:
            paths.update(exchange(sorted(probes)))
        assert set(paths) == set(seeds + others) | probes
        for ident, row in paths.items():
            assert lookup[ident] == row, (scope, ident)
        proc.stdin.close()
        assert proc.wait() == 0
    dest.write_text(json.dumps(paths, ensure_ascii=False))
    return scope, len(lookup), len(seeds), len(others)


if __name__ == "__main__":
    root, work = map(Path, sys.argv[1:3])
    (work / "stores").mkdir(exist_ok=True)
    meta = csv_rows(NOTES / "ledger-query" / "datasets.csv")
    meta.sort(
        key=lambda v: (
            int(v["key"].split("-")[1]) > 2,
            int(v["rows"]) > 10000,
            -int(v["rows"]),
        )
    )
    if len(sys.argv) > 3:
        print(run(root, work, next(m for m in meta if m["key"] == sys.argv[3])))
    else:
        with ProcessPoolExecutor(max_workers=2) as pool:
            for job in as_completed([pool.submit(run, root, work, m) for m in meta]):
                print(*job.result(), flush=True)
