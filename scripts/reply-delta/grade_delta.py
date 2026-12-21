"""Inspect support only after the entire ranking and all future pages are sealed."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from score_extra import score
from topics import PAGE

from delta import ARMS

CUTS = (1, 2, 4, 8, 16, 32, 64, 128, "end")


def audit(packet, tail, fees):
    arrival = {k: 0 for k in packet["first"]}
    limit = sum(fees[k] for k in packet["more"]["ordinary"])
    clocks = {}
    for a, (pages, lost) in tail.items():
        stamp = arrival.copy()
        for j, page in enumerate([packet["more"][a], *pages], 1):
            assert sum(fees[k] for k in page) <= (limit if j == 1 else PAGE)
            for k in page:
                assert k not in stamp
                stamp[k] = j
        assert fees.keys() - stamp.keys() == set(lost)
        assert all(fees[k] > PAGE for k in lost)
        clocks[a] = stamp
    assert clocks["direct"].keys() == clocks["delta"].keys()
    return clocks


def curve(s, out):
    data = defaultdict(Counter)
    events = defaultdict(Counter)
    for scope, turns, meta in chats(s, True):
        index, docs = addresses(turns)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        name = scope + ".json"
        packets = json.loads((out / "pages" / name).read_text())
        tails = json.loads((out / "tail" / name).read_text())
        for (cat, q), packet, tail in zip(tasks, packets, tails, strict=True):
            clocks = audit(packet, tail, fees)
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, index)
            if status not in ("valid", "nonuser"):
                continue
            need = {index[i][0] for i in flatten(raw)}
            for group in ("all", cat):
                for a, stamp in clocks.items():
                    for cut in CUTS:
                        n = sum(
                            k in stamp and (cut == "end" or stamp[k] <= cut)
                            for k in need
                        )
                        data[a, group, cut].update(
                            n=1,
                            complete=int(n == len(need)),
                            found=n,
                            required=len(need),
                        )
                missing = need - set(packet["first"])
                old = missing.intersection(packet["more"]["direct"])
                new = missing.intersection(packet["more"]["delta"])
                events[group].update(
                    wins=int(new == missing and old != missing),
                    losses=int(old == missing and new != missing),
                    new_ids=len(new - old),
                    lost_ids=len(old - new),
                    unpageable=len(need - clocks["delta"].keys()),
                )
    save(
        out / "turns.csv",
        [dict(arm=a, group=g, pages=c, **r) for (a, g, c), r in data.items()],
    )
    save(out / "changes.csv", [dict(group=g, **r) for g, r in events.items()])


def verify(control, out):
    for f in ("sources", "cost", "details", "incidents"):

        def read(root, f=f):
            with (root / (f + ".csv")).open() as fh:
                return [
                    row
                    for row in csv.DictReader(fh)
                    if row["arm"] in ("baseline", "ordinary", "direct")
                ]

        assert read(control) and read(control) == read(out), f


if __name__ == "__main__":
    s, control, out = map(Path, sys.argv[1:])
    score(
        s,
        out,
        comparisons=[(a, "direct") for a in ARMS]
        + [("delta", a) for a in ("ordinary", *ARMS[:-1])],
    )
    curve(s, out)
    verify(control, out)
