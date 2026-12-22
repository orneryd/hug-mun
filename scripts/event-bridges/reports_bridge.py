"""All signed options survive. Vary only retrieval of provisional context."""

import sys
from pathlib import Path

from closure import Scope
from event_intervals import connect
from examples import NOTES
from fiction import police
from reports import table
from selection import verified


def run(x, timelines, previous, w, out):
    raw = table(NOTES / "reports.csv")
    base = [
        r for r in police.load(previous / "trial/incidents.json") if r["arm"] == "open"
    ]
    rows = list(base)
    assert len(rows) == 54
    for r in base:
        src, stage = r["source"], r["stage"]
        name = f"fiction-{stage}-{src}.json"
        order = police.load(w / "native" / name)

        def tick(k):
            return int(raw[k]["received"])

        assert order == sorted(
            (k for k in raw if stage != "arrival" or tick(k) <= tick(src)),
            key=lambda k: (tick(k), k),
        )
        walks = police.load(x / "walks" / name)
        pairs = verified(x, name, walks)
        scope = Scope(order, pairs, {}, {})
        streams = [s["ids"] for s in police.load(timelines / "streams" / name)]
        assert all(ids == [k for k in order if k in set(ids)] for ids in streams)
        opts = r["links"]
        mandatory = {src} | opts.keys()
        guided = set(walks["reads"][0]["guided"])
        bridge, num = connect(streams, {src}, opts.keys())
        endpoints = {k for ids in streams if mandatory.intersection(ids) for k in ids}
        for arm, keys in (("both", bridge), ("one_end", endpoints), ("anchors", set())):
            got, hops = scope.expand(mandatory | guided | keys, [])
            assert mandatory <= got
            context = got - mandatory
            size = 0
            for k in got:
                a = [k, raw[k]["source"], tick(k), raw[k]["text"]]
                size += len(
                    police.wire(
                        ["seed", a]
                        if k == src
                        else [a, *opts[k]]
                        if k in opts
                        else ["context", a]
                    )
                )
            rows.append(
                dict(
                    r,
                    arm=arm,
                    relays=sorted(context),
                    bytes=size,
                    hops=hops,
                    bridges=num,
                )
            )
    (out / "incidents.json").write_bytes(police.wire(rows))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
