"""Freeze ranked passages and fictional clock choices before scoring."""

import sys
from itertools import product
from pathlib import Path

from agreement_routes import possible, shortest
from binding_rules import elapsed, query, rank, select
from binding_trial import contexts, explore, ingest, link, verify
from clauses import csv_rows
from measure import save, sha
from parallel_trial import graph
from question_audit import proposals
from specialist_extract import fictional
from stage_rules import METHODS, build, joint, own_day, revised, sighting, verify_stages


def routes(s, notes, out):
    reports, spec = fictional(notes / "temporal-agreement")
    observations = {
        r["id"]: r
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    # Use only the previously checked plate, independent of the prior answer.
    tags = {
        (r["report"], r["arm"]): r["checked"]
        for r in csv_rows(notes / "temporal-actions/results/routes.csv")
    }
    anchors = spec["anchors"]
    dist = shortest(spec["minimum_minutes_undirected"])
    last = max([a[-1] for a in anchors] + [int(r["received"]) for r in reports])
    rows = []
    clocks = []
    for r in reports:
        report = r["id"]
        obs = observations[report]
        received = int(r["received"])
        assert received == int(obs["received"])
        for label, cut in (("arrival", received), ("final", last)):
            clock = {
                "observed": int(obs["minute"]) + 1,
                "received": received + 1,
                "cut": cut + 1,
            }
            clocks.append(clock)
            for variant, minute in [
                ("observed", sighting(clock) - 1),
                ("receipt", received),
            ]:
                candidates = possible(
                    {
                        "minute": minute,
                        "received": received,
                        "place": obs["place"],
                        "pattern": tags[report, label],
                    },
                    anchors,
                    dist,
                    cut,
                    True,
                )
                assert len(candidates or []) <= 3
                reason = (
                    "unknown"
                    if candidates is None
                    else "conflict"
                    if not candidates
                    else "ambiguous"
                    if len(candidates) > 1
                    else "accepted"
                )
                rows.append(
                    {
                        "report": report,
                        "cut": label,
                        "clock": variant,
                        "minute": minute,
                        "options": " ".join(candidates or []),
                        "answer": candidates[0] if reason == "accepted" else "",
                        "reason": reason,
                    }
                )
    save(out / "clocks.csv", rows)
    return clocks


def run(s, notes, lab, prior):
    out = lab / "output"
    baseline = prior / "follow/output"
    probe = prior / "prior"
    tests, pairs, picks = [], [], []
    records = ingest(s, notes, lab, tests, True)
    assert (out / "vehicles.csv").read_bytes() == (
        baseline / "vehicles.csv"
    ).read_bytes()
    panels = contexts(s, notes, lab, probe, records)
    chains = graph(probe, lab, panels)
    edges, comparisons = build(probe, lab, panels)
    readings = {
        n: [query(ws, x[k], True) for k in "ab"]
        for n, _, ws, x in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    old = {
        r["name"]: r
        for r in csv_rows(baseline / "predictions.csv")
        if r["arm"] == "ties"
    }
    predictions = []
    diagnostic = []
    exploratory = []
    control = []
    for panel, (r, _, local) in enumerate(panels, 1):
        name = r["name"]
        items = [x for slots in local.values() for x in slots]
        pools = []
        for q in readings[name]:
            pool = rank(q, items, tests)
            explore(pool)
            pools.append(pool["ties"])
        left, right = map(revised, pools)
        plain, _ = joint(*pools, set())
        independent = [select(x) for x in pools]
        stages = [select(left), select(right)]
        distinct, _ = joint(left, right, set())
        linked, rewards = joint(left, right, edges)
        one, partial = joint(left, right, edges, 1)
        any_edge, weak = joint(left, right, edges, 0)
        cross = [(a[1]["uid"], b[1]["uid"]) for a, b in product(left, right)]
        options = sum(tuple(sorted(pair)) in edges for pair in cross)
        assert weak == options
        diagnostic.append(
            {
                "name": name,
                "left": len(left),
                "right": len(right),
                "pairs": len(cross),
                "shared_slot": sum(a == b for a, b in cross),
                "linked": options,
                "rewarded": rewards,
            }
        )
        for arm, selected in zip(
            (*METHODS, "one", "any", "plain"),
            (independent, stages, distinct, linked, one, any_edge, plain),
            strict=True,
        ):
            row = {"name": name, "arm": arm, "days": ""}
            for k, pick in zip("ab", selected, strict=True):
                row[k] = pick[0]["turn"] if pick else 0
                row[k + "_slot"] = pick[0]["uid"] if pick else 0
                row[k + "_usable"] = int(bool(pick and own_day(pick[1])))
                if pick:
                    picks.append(pick[1])
            if all(selected):
                p = link(selected[0][1], selected[1][1], chains[panel])
                pairs.append(p)
                row["days"] = elapsed(p) or ""
            if arm == "ties":
                assert {k: str(v) for k, v in row.items()} == old[name]
            if arm == "plain":
                control.append(row)
            elif arm in METHODS:
                predictions.append(row)
            else:
                exploratory.append(
                    row | {"rewarded": partial if arm == "one" else weak}
                )
    assert len(predictions) == 800 and len(exploratory) == 400
    assert len(control) == 200
    save(out / "plain.csv", control)
    save(out / "control.csv", [{"file": "plain.csv", "sha256": sha(out / "plain.csv")}])
    save(out / "exploratory.csv", exploratory)
    save(
        out / "sensitivity.csv",
        [{"file": "exploratory.csv", "sha256": sha(out / "exploratory.csv")}],
    )
    clocks = routes(s, notes, out)
    verify(tests, pairs)
    verify_stages(comparisons, picks, clocks)
    save(out / "predictions.csv", predictions)
    save(out / "pairs.csv", diagnostic)
    save(out / "edges.csv", [{"a": a, "b": b} for a, b in sorted(edges)])
    assert sha(baseline.parent / "dates.csv") == next(
        r["sha256"]
        for r in csv_rows(baseline / "frozen.csv")
        if r["file"] == "dates.csv"
    )
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "predictions.csv",
                "pairs.csv",
                "clocks.csv",
                "edges.csv",
                "vehicles.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
