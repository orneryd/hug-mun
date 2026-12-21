"""Replay fictional reports with the same first page and one 512-byte follow-up."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, grade, options
from incident_follow import propose
from measure import save
from reports import table


def load(path):
    return json.loads(path.read_text())


def prior(path, arm):
    return {
        (r["stage"], r["cap"], r["source"]): r
        for r in load(path / "incidents.json")
        if r["arm"] == arm
    }


def delivered(row):
    return {row["source"], *row["links"], *row["relays"]}


def follow(root, arm, order, pairs, relay_fees, fees, opts):
    left = 512
    chosen = dict(root["links"])
    relays = list(root["relays"])
    for k in order:
        size = relay_fees[k] if k in relay_fees else fees[k]
        if size > left:
            continue
        left -= size
        if k in relay_fees:
            relays.append(k)
        else:
            chosen[k] = opts[k]
    return dict(
        root,
        arm=arm,
        links=chosen,
        relays=relays,
        pairs=pairs,
        bytes=root["bytes"] + 512 - left,
    )


def run(s, t, out, *, native=None, extra_orders=None):
    """Additional policies may permute only the already eligible final page queue."""
    native = native or out / "native"
    raw = table(NOTES / "reports.csv")
    first = prior(t / "one", "ordinary")
    controls = {a: prior(t / "c", a) for a in ("ordinary", "expanded")}
    rows = []
    totals = defaultdict(Counter)

    def tick(k):
        return int(raw[k]["received"])

    for case in propose(s / "evidence-stop-v1/native"):
        src, stage = case["source"], case["stage"]
        filename = f"fiction-{stage}-{src}.json"
        order = load(native / filename)
        query = load(t / "one/queries" / filename)
        admitted = {r["id"] for r in query["reports"]}
        assert order == sorted(admitted, key=lambda k: (tick(k), k))
        assert admitted == {
            k for k in raw if stage != "arrival" or tick(k) <= tick(src)
        }
        data = load(t / "one/walks" / filename)
        (walk,) = data["reads"]
        assert walk["starts"] == [src] and data["pairs"] == query["pairs"]
        guided = set(walk["guided"])
        opts = options(case)
        view, overflow = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        assert not overflow and fees.keys() == opts.keys()
        assert guided | opts.keys() <= admitted
        for cap in (512, 1024):
            key = stage, cap, src
            root = first.pop(key)
            assert root["bytes"] <= cap + 512
            visible = delivered(root)
            pairs = [p for p in data["pairs"] if visible.intersection(p)]
            relay_fees = {}
            for a, b in pairs:
                for k in {a, b} - visible:
                    r = raw[k]
                    relay_fees[k] = len(
                        wire(["relay_link", a, b, k, r["source"], tick(k), r["text"]])
                    )
            # The admission list is broader than the typed link and citation queue.
            eligible = visible | opts.keys() | relay_fees.keys()
            assert eligible <= admitted
            pending = [k for k in order if k in eligible - visible]
            arms = [control.pop(key) for control in controls.values()]
            assert arms[1]["pairs"] == pairs
            orders = {
                "cursor": pending,
                "guided_cursor": sorted(pending, key=lambda k: k not in guided),
            }
            if extra_orders:
                extra = extra_orders(
                    key, tuple(order), tuple(pending), frozenset(guided)
                )
                assert not (extra.keys() & (orders.keys() | controls.keys()))
                assert all(Counter(q) == Counter(pending) for q in extra.values())
                orders.update(extra)
            for name, queue in orders.items():
                arms.append(follow(root, name, queue, pairs, relay_fees, fees, opts))
            for row in arms:
                shown = delivered(row)
                assert visible <= shown <= eligible
                assert row["decision"] is None and not row["partial"]
                assert not set(row["links"]).intersection(row["relays"])
                assert root["bytes"] <= row["bytes"] <= root["bytes"] + 512
                assert all(k in opts and opts[k] == v for k, v in row["links"].items())
                rows.append(row)
                totals[stage, cap, row["arm"]].update(
                    n=1,
                    admitted=len(admitted),
                    eligible=len(eligible),
                    delivered=len(shown),
                    eligible_complete=int(shown == eligible),
                    scope_complete=int(shown == admitted),
                    empty_guided=int(not guided),
                    no_guided_pending=int(not guided.intersection(pending)),
                    no_pending=int(not pending),
                    pairs=len(row["pairs"]),
                    paired=sum(set(p) <= shown for p in row["pairs"]),
                    abstain=int(row["decision"] is None),
                )
    assert not first and not any(controls.values())
    assert (
        sum(
            r["arm"] in {"ordinary", "expanded", "cursor", "guided_cursor"}
            for r in rows
        )
        == 432
    )
    (out / "incidents.json").write_bytes(wire(rows))
    save(
        out / "incident_coverage.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in totals.items()],
    )
    grade(out)
    with (out / "incidents.csv").open() as f, (t / "c/incidents.csv").open() as old:
        assert [r for r in csv.DictReader(f) if r["arm"] in controls] == [
            r for r in csv.DictReader(old) if r["arm"] in controls
        ]


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
