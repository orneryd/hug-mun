"""Continue only within the sealed list of short-read proposals."""

import json
import sys
from pathlib import Path

from cursor import LIMITS, wire
from dialogue_pack import chats
from inventory import addresses
from pack_source import dump
from page import Reader

from grade_spans import evaluate
from reports_span import reports
from span_index import boundaries, excerpt

MODES = ("protected", "spare", "full", "one", "adjacent", "mixed")


def expand(arms, cap, extra, records, parents, prices):
    start = arms["protected"]
    initial = set(start["opened"])
    assert start["preview"] == 0 and start["bytes"] <= cap
    proposals = [(k, l, r) for k, l, r in arms["preview"]["spans"] if k not in initial]
    limits = {a: 0 if a in ("protected", "spare") else extra for a in MODES}
    extended = {"protected": start}
    for mode in MODES[1:]:
        budget = limits[mode] or cap - start["bytes"]
        added = []
        spent = 0
        if mode in ("full", "mixed"):
            for k, _, _ in proposals:
                if spent + prices[k] <= budget:
                    added.append(k)
                    spent += prices[k]
        blocked = set(added)
        pieces = []
        charge = 0
        if mode != "full":
            for k, l, r in proposals:
                if k in blocked:
                    continue
                if mode == "adjacent":
                    cuts = list(boundaries(records[k][-1]))
                    pos = cuts.index((l, r))
                    l, r = (
                        cuts[max(0, pos - 1)][0],
                        cuts[min(len(cuts) - 1, pos + 1)][1],
                    )
                fee = len(excerpt(records[k], parents[k], l, r))
                if spent + fee <= budget and fee < prices[k]:
                    pieces.append([k, l, r])
                    spent += fee
                    charge += fee
        assert spent <= budget and initial.isdisjoint(blocked)
        extended[mode] = {
            "opened": start["opened"] + added,
            "spans": pieces,
            "preview": charge,
            "bytes": start["bytes"] + spent,
        }
    assert extended["mixed"]["opened"] == extended["full"]["opened"]
    return extended, limits


def run(s, native, base, out):
    folder = out / "results"
    folder.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        reader = Reader(s / "chain-reader-v1/final/chains", scope)
        parents = {a: u for u, a in zip(reader.keys, reader.replies, strict=True) if a}
        _, docs = addresses(ts)
        records = {
            k: [k, t["role"], t["time_anchor"], t["content"]] for k, t in docs.items()
        }
        prices = {k: len(wire(r)) for k, r in records.items()}
        name = scope + ".json"
        cases = json.loads((base / "results" / name).read_text())
        payload = []
        for case in cases:
            turn = {}
            for cap in LIMITS:
                turn[cap], limits = expand(
                    case[str(cap)], cap, 32000, records, parents, prices
                )
            payload.append(turn)
        assert len(payload) == 20
        (folder / name).write_text(dump(payload))
    evaluate(s, out, modes=MODES, allowances=limits)
    reports(native, out, expand)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
