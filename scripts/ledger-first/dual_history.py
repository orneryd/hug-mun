"""Replay in source order before looking up any question. No future turns."""

import gzip
import json

from dual_infer import evidence
from event_frames import propose
from reader import load


def replay(stream):
    last = {}
    pending = {}
    turn = -1
    for source, pos, topic, occurred, cue in stream:
        if source != turn:
            if source <= turn:
                raise ValueError("out-of-order input")
            last.update(pending)
            pending.clear()
            turn = source
        if not topic:
            continue
        if topic in last:
            yield pos, last[topic], cue
        if occurred:
            pending[topic] = pos


def history(scope, root, oc):
    msgs = dict(load(root / "inputs" / (scope + ".json")))
    with (
        gzip.open(oc / "occur" / "stores" / scope / "events.jsonl.gz", "rt") as events,
        (root / "parsed" / (scope + ".jsonl")).open() as records,
    ):
        for i, (line, raw) in enumerate(zip(events, records, strict=True), 1):
            event, decision = json.loads(line)
            r = json.loads(raw)
            assert event["recorded"] == i and event["source"] == "e" + r["key"]
            t = r["src"]
            text = msgs[t][r["start"] : r["stop"]]
            subject = propose(scope, r, text)["subject"]["text"].lower()
            yield (
                t,
                event["source"],
                subject,
                decision["occurrence"] == "happened",
                bool(event["cues"]["attempted"] or evidence(text)),
            )


def prior_quotes(scope, root, oc, groups):
    edges = list(replay(history(scope, root, oc)))
    rows = {}
    for pos, prev, cue in edges:
        a, b = groups.get(pos), groups.get(prev)
        if a and b and a[0] == b[0] and a != b:
            continue
        rows[pos] = (prev, cue)
    return edges, rows


def expand(arms, paths, links, spans, rank):
    direct, common = arms["dual"]
    extra = {links[k][0] for k in direct if k in links} - set(direct)
    subset = {links[k][0] for k in direct if k in links and links[k][1]} - set(direct)
    for k in extra:
        paths.setdefault(k, spans[k])
    for arm, add in (("history", extra), ("cued", subset)):
        arms[arm] = direct, sorted(set(common) | add, key=rank)
