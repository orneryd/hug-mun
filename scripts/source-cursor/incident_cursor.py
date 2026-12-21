"""Selective report delivery. Both endpoints and all directions for a pair travel together."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from incident_follow import propose
from measure import save
from reports import sign, table

from cursor import wire


def options(r):
    links = defaultdict(lambda: [[], [], []])
    for j, role in enumerate(("conditional", "open", "undated")):
        for key, d in r[role]:
            links[key][j].extend(d if j == 2 else [d])
    return links


def deliver(raw, r, cap, arm, reorder=None):
    src = r["source"]
    links = options(r)

    def report(k):
        record = raw[k]
        return [k, record["source"], int(record["received"]), record["text"]]

    order = sorted(links, key=lambda k: (int(raw[k]["received"]), k))
    if arm != "receipt":
        preferred = [key for key, _ in r["reads"]["graph"]]
        order = list(dict.fromkeys(preferred + order))
    sent = wire(["seed", report(src)])
    assert len(sent) <= cap
    if arm == "index":
        sent += wire(["index", [[k, *links[k]] for k in order]])
        if len(sent) > cap:
            return wire(["seed", report(src)]), True

    def encode(k):
        return wire([report(k)] if arm == "index" else [report(k), *links[k]])

    if reorder is not None:
        ranked = reorder(raw, src, arm, order, encode, cap - len(sent))
        assert sorted(ranked) == sorted(order)
        order = ranked
    for k in order:
        row = encode(k)
        if len(sent) + len(row) <= cap:
            sent += row
    return sent, False


def read(native, out, *, arms=("receipt", "index", "local"), reorder=None):
    reports = table(NOTES / "reports.csv")
    rows = []
    for r in propose(native):
        src = r["source"]
        for cap in (512, 1024):
            for arm in arms:
                sent, overflow = deliver(reports, r, cap, arm, reorder)
                assert len(sent) <= cap
                data = list(map(json.loads, sent.splitlines()))
                assert data[0][1][0] == src
                index = (
                    {k: tags for k, *tags in data[1][1]}
                    if arm == "index" and not overflow
                    else {}
                )
                got = {}
                for row in data[2 if arm == "index" and not overflow else 1 :]:
                    (k, _origin, received, text), *tags = row
                    assert reports[k]["text"] == text and k not in got
                    if r["stage"] == "arrival":
                        assert received <= int(reports[src]["received"])
                    got[k] = index[k] if index else tags
                    assert got[k] == options(r)[k]
                rows.append(
                    {
                        "stage": r["stage"],
                        "source": src,
                        "cap": cap,
                        "arm": arm,
                        "links": got,
                        "overflow": overflow,
                        "bytes": len(sent),
                        "decision": None,
                    }
                )
    (out / "incidents.json").write_text(json.dumps(rows, sort_keys=True))


def grade(out):
    keys = table(NOTES / "routes-key.csv")
    raw = table(NOTES / "reports.csv")
    counts = defaultdict(Counter)
    for row in json.loads((out / "incidents.json").read_text()):
        src = row["source"]
        a = keys[src]
        want = set()
        for k, b in keys.items():
            if b["origin"] != k or a["entity"] != b["entity"]:
                continue
            if row["stage"] == "arrival" and int(raw[k]["received"]) > int(
                raw[src]["received"]
            ):
                continue
            ta, tb = int(a["minute"]), int(b["minute"])
            if min(ta, tb) >= 0 and ta != tb:
                want.add((k, sign(tb - ta)))
        firm = set()
        open_ = set()
        undated = 0
        for k, (fixed, unknown, without_clock) in row["links"].items():
            if without_clock:
                assert not fixed and not unknown
                undated += 1
            firm.update((k, d) for d in fixed)
            open_.update((k, d) for d in unknown)
        got = firm | open_
        counts[row["stage"], row["cap"], row["arm"]].update(
            n=1,
            required=len(want),
            firm_hits=len(firm & want),
            firm_extras=len(firm - want),
            open_hits=len(open_ & want),
            open_extras=len(open_ - want),
            exact=int(got == want),
            exact_nonempty=int(bool(want) and got == want),
            undated=undated,
            overflow=int(row["overflow"]),
            payload=row["bytes"],
        )
    save(
        out / "incidents.csv",
        [dict(stage=t, cap=b, arm=a, **v) for (t, b, a), v in counts.items()],
    )


if __name__ == "__main__":
    native, out = map(Path, sys.argv[1:])
    read(native, out)
    grade(out)
