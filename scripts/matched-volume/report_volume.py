"""Change only provisional evidence for admitted fictional sightings."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from closure import Scope
from examples import NOTES
from fiction import police
from matching import RADII, controls, windows
from measure import save
from reports import table
from selection import verified


def run(x, timelines, previous, w, out):
    raw = table(NOTES / "reports.csv")
    prior = police.load(previous / "trial/incidents.json")
    tick = {k: int(r["received"]) for k, r in raw.items()}
    shown = {}
    rows = []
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
        streams = [s["ids"] for s in police.load(timelines / "streams" / name)]
        assert all(ids == [k for k in order if k in set(ids)] for ids in streams)
        opts = r["links"]
        mandatory = {src} | opts.keys()
        start = mandatory | set(walks["reads"][0]["guided"])

        def grow(keys, scope=scope, start=start):
            return scope.expand(start | keys, [])[0]

        full, span, pad = windows(streams, mandatory)
        base = grow(set())
        broad = grow(full)
        bridge = police.delivered(r)
        choices = {
            "anchors": base,
            "bridge": bridge,
            "span": grow(span),
            "protected": grow(pad),
            "broad": broad,
        }
        assert base <= bridge <= choices["span"] <= choices["protected"] <= broad
        prev = choices["protected"]
        for n in RADII:
            more = grow(windows(streams, mandatory, n)[2])
            assert prev <= more <= broad
            choices[f"pad{n}"] = more
            prev = more
        fees = {}
        for k in order:
            a = [k, raw[k]["source"], tick[k], raw[k]["text"]]
            fees[k] = len(
                police.wire(
                    ["seed", a]
                    if k == src
                    else [a, *opts[k]]
                    if k in opts
                    else ["context", a]
                )
            )
        choices.update(controls(scope, [], base, broad, fees, "20261221/" + name))
        for arm, got in choices.items():
            assert mandatory <= got <= scope.ids
            shown[arm, stage, src] = got
            rows.append(
                {
                    "arm": arm,
                    "stage": stage,
                    "source": src,
                    "cap": "open",
                    "overflow": False,
                    "links": opts,
                    "decision": r["decision"],
                    "relays": sorted(got - mandatory),
                    "bytes": sum(fees[k] for k in got),
                }
            )
    results = []
    for stage, a, b, old, report, event in police.load(previous / "trial/pairs.json"):
        first, last = sorted((a, b), key=lambda k: (tick[k], k))
        for arm in choices:
            reached = first in shown[arm, stage, last] or (
                (stage != "arrival" or tick[a] == tick[b])
                and last in shown[arm, stage, first]
            )
            if arm == "bridge":
                assert reached == old
            results.append([arm, stage, a, b, reached, report, event])
    (out / "incidents.json").write_bytes(police.wire(rows))
    (out / "pairs.json").write_bytes(police.wire(results))


def grade_reports(out):
    police.grade(out)
    labels = table(NOTES / "routes-key.csv")

    def wrong(a, b):
        return labels[a]["entity"] != labels[b]["entity"]

    rows = police.load(out / "incidents.json")
    views = {(r["stage"], r["source"]): r for r in rows if r["arm"] == "broad"}
    counts = defaultdict(Counter)
    for r in rows:
        src, arm, stage = r["source"], r["arm"], r["stage"]
        ref = views[stage, src]
        assert r["links"] == ref["links"] and r["decision"] is None
        got = set(r["relays"])
        missing = set(ref["relays"]) - got
        counts[stage, arm].update(
            views=1,
            identity_withheld=1,
            context=len(got),
            wrong_context=sum(wrong(src, k) for k in got),
            dropped=len(missing),
            lost_same=sum(not wrong(src, k) for k in missing),
            changed=int(got != set(ref["relays"])),
            ambiguous=sum(bool(o) for _, o, _ in r["links"].values()),
            opposed=sum(len(set(o)) > 1 for _, o, _ in r["links"].values()),
            cross_entity=sum(wrong(src, k) for k in r["links"]),
        )
    pairs = police.load(out / "pairs.json")
    reached = {
        (stage, a, b) for arm, stage, a, b, ok, _, _ in pairs if arm == "broad" and ok
    }
    for arm, stage, a, b, ok, _, event in pairs:
        x, y = [int(labels[k]["truth_minute"]) for k in (a, b)]
        want = (x > y) - (x < y)
        counts[stage, arm].update(
            pairs=1,
            correct=int(ok and event == want),
            wrong=int(ok and event is not None and event != want),
            withheld=int(not ok or event is None),
            lost_order=int(not ok and event == want and (stage, a, b) in reached),
            same_order=int(ok and event == want and not wrong(a, b)),
        )
    save(
        out / "reports.csv",
        [dict(stage=t, arm=a, **v) for (t, a), v in sorted(counts.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
