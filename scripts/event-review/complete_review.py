"""Close stored evidence obligations without overwriting the ordinary read."""

import json
import sys
from pathlib import Path

from cursor import LIMITS, wire
from dialogue_pack import chats
from examples import NOTES
from pack_source import dump
from reports import table

from read_review import snapshot
from review import PAGE, inspect, join, required, restore
from review_reports import relay_pairs

EXTRA = ("conflicts", "reread", "repair", "possible")


def demand(state, ordinary, parents, groups, arm):
    partial, full, _, related, _ = state
    seen = full.union(ordinary["more"])
    want = set(partial) if arm != "conflicts" else set()
    if arm == "possible":
        want.update(k for pair in related for k in pair)
    components = required(seen | partial.keys() | want, parents, groups)
    held = {k for c in components for k in c}
    needed = (want | held) - seen
    return sorted(needed, key=lambda k: (k not in held, k)), components


def build(state, ordinary, parents, groups, docs, graph, arm):
    partial = state[0]
    keys, components = demand(state, ordinary, parents, groups, arm)
    pairs = state[3] if arm == "possible" else []
    if not keys and not pairs:
        return {"add": [], "bytes": 0, "pages": 0, "patched": 0}
    chunks = [wire(["review_only", "disputed" if components else "unverified", pairs])]
    patched = 0
    for k in keys:
        t = docs[k]
        row = [k, t["role"], t["time_anchor"], t["content"]]
        if graph.get(k):
            row.extend(["review", graph[k]])
        payload = wire(row)
        if k in partial and arm in ("repair", "possible"):
            patch = restore(row, partial[k])
            if len(patch) < len(payload):
                middle = t["content"][slice(*partial[k])]
                assert join(k, partial[k], middle, json.loads(patch)) == t["content"]
                payload = patch
                patched += 1
        chunks.append(payload)
    stream = b"".join(chunks)
    frames = [stream[i : i + PAGE] for i in range(0, len(stream), PAGE)]
    complete = b"".join(frames)
    assert [json.loads(line)[0] for line in complete.splitlines()[1:]] == keys
    return {"add": keys, "bytes": len(stream), "pages": len(frames), "patched": patched}


def run(s, prior, initial, out):
    dest = out / "pages"
    dest.mkdir(parents=True)
    graph = json.loads((s / "action-rows-v1/replay/disputes.json").read_text())
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        _, docs, parents, actions, groups, _ = snapshot(s, scope, ts)
        raw = json.loads((prior / "results" / name).read_text())
        links, pages = json.loads((initial / "pages" / name).read_text())
        results = []
        for source, packet in zip(raw, pages, strict=True):
            row = {}
            for cap in map(str, LIMITS):
                first = source[cap]["notice"]
                state = inspect(first, parents, groups, links, docs, actions)
                ordinary = packet[cap]["ordinary"]
                row[cap] = {
                    a: build(state, ordinary, parents, groups, docs, graph[scope], a)
                    for a in EXTRA
                }
            results.append(row)
        (dest / name).write_text(dump(results))


def reports(native, initial, out):
    raw = table(NOTES / "reports.csv")
    result = []
    for row in json.loads((initial / "incidents.json").read_text()):
        if row["arm"] != "ordinary":
            continue
        stage = row["stage"]
        src = row["source"]
        visible = {src} | set(row["links"])
        pairs = relay_pairs(native, raw, stage, src, visible)
        cost = 0
        extra = []
        for a, b in pairs:
            missing = [k for k in (a, b) if k not in visible]
            if not missing:
                continue
            (k,) = missing
            r = raw[k]
            extra.append(k)
            cost += len(
                wire(
                    ["relay_link", a, b, k, r["source"], int(r["received"]), r["text"]]
                )
            )
        for arm in ("ordinary", "trace"):
            use = cost if arm == "trace" else 0
            result.append(
                {
                    **row,
                    "arm": arm,
                    "pairs": pairs,
                    "relays": extra if use else [],
                    "bytes": row["bytes"] + use,
                    "extra": use,
                    "pages": (use + 511) // 512,
                }
            )
    assert len(result) == 216
    (out / "incidents.json").write_text(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    s, native, prior, initial, out = map(Path, sys.argv[1:])
    run(s, prior, initial, out)
    reports(native, initial, out)
