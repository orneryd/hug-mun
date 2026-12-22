"""Same expansion on visible sightings. Keep alternatives and all source references."""

import sys
from pathlib import Path

from closure import Scope
from examples import NOTES
from fiction import police
from read_activity import Activity, extend
from reports import table
from selection import verified


def run(x, w, prior_dir, e, native, out):
    raw = table(NOTES / "reports.csv")
    tick = {k: int(r["received"]) for k, r in raw.items()}
    prior = police.load(prior_dir / "trial/incidents.json")
    exits = {
        (stage, k): (at, gates["cursor"])
        for stage, k, at, _, gates, *rest in police.load(e / "trial/views.json")
    }
    rows = []
    shown = {}
    for r in prior:
        src, stage = r["source"], r["stage"]
        name = f"fiction-{stage}-{src}.json"
        order = police.load(w / "native" / name)
        assert order == sorted(
            (k for k in raw if stage != "arrival" or tick[k] <= tick[src]),
            key=lambda k: (tick[k], k),
        )
        walks = police.load(x / "walks" / name)
        scope = Scope(order, verified(x, name, walks), {}, {})
        index = Activity(native, name, order)
        base = police.delivered(r)
        at, stop = exits[stage, src]
        assert base == at.keys()
        seeds = (
            index.search(index.terms[src]) | {src} | set(walks["reads"][0]["guided"])
        )
        arms = extend(index, scope, [], base, seeds)
        early = {}
        if stop:
            early = extend(
                index, scope, [], {k for k, v in at.items() if v <= stop}, seeds
            )
        mandatory = {src} | r["links"].keys()
        assert mandatory <= base and r["decision"] is None
        fees = {}
        for k in order:
            a = [k, raw[k]["source"], tick[k], raw[k]["text"]]
            fees[k] = len(
                police.wire(
                    ["seed", a]
                    if k == src
                    else [a, *r["links"][k]]
                    if k in r["links"]
                    else ["context", a]
                )
            )
        assert sum(fees[k] for k in base) == r["bytes"]
        for arm, got in arms.items():
            shown[arm, stage, src] = got
            rows.append(
                {
                    **r,
                    "arm": arm,
                    "relays": sorted(got - mandatory),
                    "bytes": sum(fees[k] for k in got),
                    "early": sorted(early[arm]) if stop else [],
                }
            )
    assert len(rows) == 54 * 6
    results = []
    for label, stage, a, b, old, report, event in police.load(
        prior_dir / "trial/pairs.json"
    ):
        assert label == "broad"
        first, last = sorted((a, b), key=lambda k: (tick[k], k))
        for arm in arms:
            reached = first in shown[arm, stage, last] or (
                (stage != "arrival" or tick[a] == tick[b])
                and last in shown[arm, stage, first]
            )
            if arm == "broad":
                assert reached == old
            results.append([arm, stage, a, b, reached, report, event])
    (out / "incidents.json").write_bytes(police.wire(rows))
    (out / "pairs.json").write_bytes(police.wire(results))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
