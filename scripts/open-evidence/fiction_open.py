"""Exhaust the directional options and their checked provenance in each receipt scope."""

import sys
from pathlib import Path

from closure import Scope
from examples import NOTES
from fiction import police
from reports import table
from selection import verified


def run(s, x, timelines, joint, w, out):
    raw = table(NOTES / "reports.csv")

    def tick(k):
        return int(raw[k]["received"])

    rows = [
        r for r in police.load(joint / "trial/incidents.json") if r["arm"] == "joint"
    ]
    assert len(rows) == 108
    for case in police.propose(s / "evidence-stop-v1/native"):
        stage, src = case["stage"], case["source"]
        name = f"fiction-{stage}-{src}.json"
        order = police.load(w / "native" / name)
        assert order == sorted(
            (k for k in raw if stage != "arrival" or tick(k) <= tick(src)),
            key=lambda k: (tick(k), k),
        )
        walks = police.load(x / "walks" / name)
        pairs = verified(x, name, walks)
        scope = Scope(order, pairs, {}, {})
        guided = set(walks["reads"][0]["guided"])
        streams = [
            r["ids"]
            for r in police.load(timelines / "streams" / name)
            if src in r["ids"]
        ]
        opts = dict(police.options(case))
        assert src not in opts
        for arm, seeds, paths, skip in (
            ("open", {src} | opts.keys() | guided, streams, ()),
            ("directions", {src} | opts.keys(), [], ("pair",)),
            ("archive", set(order), [], ()),
        ):
            found, hops = scope.expand(seeds, paths, skip)
            context = found - opts.keys() - {src}
            payload = 0
            for k in order:
                if k not in found:
                    continue
                row = [k, raw[k]["source"], tick(k), raw[k]["text"]]
                content = (
                    ["seed", row]
                    if k == src
                    else ([row, *opts[k]] if k in opts else ["context", row])
                )
                payload += len(police.wire(content))
            rows.append(
                {
                    "source": src,
                    "stage": stage,
                    "cap": "open",
                    "arm": arm,
                    "bytes": payload,
                    "decision": None,
                    "links": opts,
                    "relays": sorted(context),
                    "overflow": False,
                    "hops": hops,
                }
            )
    assert len(rows) == 270
    (out / "incidents.json").write_bytes(police.wire(rows))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
