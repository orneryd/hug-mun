"""Compare typed citations and guided reach using the original authorized queue."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from measure import save
from reports import table
from reports_read import check


def run(s, base, control, out, first=None):
    raw = table(NOTES / "reports.csv")

    def prior(path, arm):
        return {
            (r["stage"], r["cap"], r["source"]): r
            for r in json.loads((path / "incidents.json").read_text())
            if r["arm"] == arm
        }

    initial = prior(base / "main", "initial")
    expected = prior(control, "neutral_both")
    if first:
        frozen = prior(first, "ordinary")
    records = []
    activity = defaultdict(Counter)
    for case in propose(s / "evidence-stop-v1/native"):
        src = case["source"]
        stage = case["stage"]
        data = json.loads(
            ((first or out) / "walks" / f"fiction-{stage}-{src}.json").read_text()
        )
        walk = data["reads"][0]
        assert walk["starts"] == [src]
        opts = options(case)
        view, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        for cap in (512, 1024):
            root = initial.pop((stage, cap, src))
            control_row = expected.pop((stage, cap, src))
            visible = set(root["links"]) | {src}
            pairs = [p for p in data["pairs"] if visible.intersection(p)]
            assert pairs == control_row["pairs"]
            queue = {
                k: (1 / (25 + i) / fees[k], fees[k])
                for i, k in enumerate(k for k in fees if k not in visible)
            }
            traces = set()

            def add_pairs(pairs, visible, queue, traces):
                for a, b in pairs:
                    for k in (a, b):
                        if k in visible:
                            continue
                        r = raw[k]
                        size = len(
                            wire(
                                [
                                    "relay_link",
                                    a,
                                    b,
                                    k,
                                    r["source"],
                                    int(r["received"]),
                                    r["text"],
                                ]
                            )
                        )
                        traces.add(k)
                        queue[k] = (1 / (25 + len(queue)) / size, size)

            add_pairs(pairs, visible, queue, traces)
            guided = set(walk["guided"])
            arms = [
                ("ordinary", set()),
                ("direct", traces),
                ("guided", guided),
                ("both", guided | traces),
            ]
            if first:
                original = frozen.pop((stage, cap, src))
                assert original == dict(control_row, arm="ordinary")
                assert original["bytes"] <= cap + 512
                root = original
                sent = set(root["links"]) | set(root["relays"])
                queue = {k: v for k, v in queue.items() if k not in sent}
                arms = [
                    ("ordinary", set()),
                    ("both", guided | traces),
                    ("expanded", set()),
                ]
            for arm, boost in arms:
                if arm == "expanded":
                    visible = visible | sent
                    expanded = [p for p in data["pairs"] if visible.intersection(p)]
                    add_pairs(
                        [p for p in expanded if p not in pairs], visible, queue, traces
                    )
                    pairs = expanded
                    boost = guided | traces
                left = 512
                chosen = dict(root["links"])
                extra = list(root["relays"]) if first else []

                def weight(k, boost=boost, queue=queue):
                    return -queue[k][0] * (4 if k in boost else 1)

                for k in sorted(queue, key=weight):
                    if queue[k][1] > left:
                        continue
                    left -= queue[k][1]
                    if k in traces:
                        extra.append(k)
                    else:
                        chosen[k] = opts[k]
                row = {
                    **root,
                    "links": chosen,
                    "arm": arm,
                    "relays": extra,
                    "pairs": pairs,
                    "bytes": root["bytes"] + 512 - left,
                }
                assert not set(extra) & set(chosen)
                if first:
                    assert root["bytes"] <= row["bytes"] <= root["bytes"] + 512
                    assert row["bytes"] <= cap + 1024
                    assert set(root["links"]) <= set(chosen)
                    assert set(root["relays"]) <= set(extra)
                    assert row["decision"] is None
                elif arm == "ordinary":
                    assert json.loads(wire(row)) == dict(control_row, arm=arm)
                records.append(row)
                activity[stage, cap, arm].update(
                    n=1,
                    no_new=int(not boost.intersection(queue)),
                    empty_guided=int(not guided),
                )
    assert not initial and not expected
    (out / "incidents.json").write_bytes(wire(records))
    save(
        out / "incident_activity.csv",
        [dict(stage=t, cap=b, arm=a, **v) for (t, b, a), v in activity.items()],
    )
    if first:
        from incident_cursor import grade

        assert not frozen
        keys = table(NOTES / "routes-key.csv")
        counts = defaultdict(Counter)
        for row in records:
            shown = {row["source"]} | set(row["links"]) | set(row["relays"])
            assert all(keys[b]["origin"] == a for a, b in row["pairs"])
            counts[row["stage"], row["cap"], row["arm"]].update(
                n=1,
                exposed=len(row["pairs"]),
                paired=sum(set(p) <= shown for p in row["pairs"]),
                abstain=1,
            )
        save(
            out / "relays.csv",
            [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in counts.items()],
        )
        grade(out)
    else:
        check(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
