"""Read the scoring side only after freezing all paths and delivery choices."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from evaluate_events import panels_for
from grade_cursor import bootstrap
from grade_spans import delivered
from incident_cursor import grade
from inventory import addresses
from measure import save
from read_review import snapshot
from review import required

from routes import ARMS, SIZES


def verify(page, parents, groups, fees, base, limit):
    extra = set(page["more"])
    assert len(extra) == len(page["more"]) and extra.isdisjoint(base)
    both = base | extra
    held = required(both, parents, groups)
    missing = {x for group in held for x in group} - both
    status = "need_sources" if missing else "disputed" if held else "unverified"
    assert page["header"] == [status, sorted(missing), [], []]
    assert (
        sum(fees[k] for k in extra) + len(wire(page["header"])) == page["cost"] <= limit
    )
    return both, missing


def run(s, prior, out, priced=False, reserve=False):
    from cost import COST, PAIRS

    arms = COST if priced else ARMS
    pairs = (
        PAIRS
        if priced
        else [
            *((a, "ordinary") for a in ARMS[1:]),
            ("semantic", "near"),
            ("union", "near"),
        ]
    )
    if reserve:
        import reserve_routes as policy

        arms, pairs = policy.ARMS, policy.PAIRS
    coverage = defaultdict(Counter)
    activity = defaultdict(Counter)
    changes = defaultdict(Counter)
    reach = defaultdict(Counter)
    history = defaultdict(Counter)
    chats_by_id = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            scope = g["scope"]
            ts, meta = chats_by_id.pop(scope)
            name = scope + ".json"
            r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
            ix, _ = addresses(ts)
            replies = dict(zip(r.keys, r.replies, strict=True))
            values = defaultdict(list)
            for k, *entry in g["values"]:
                values[k].append(entry)
            pages = json.loads((out / "pages" / name).read_text())
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            questions = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            for (cat, q, alt), row in zip(questions, pages, strict=True):
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, _ = sources(ids, ix)
                target = (
                    {ix[x][0] for x in flatten(ids)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                panels = panels_for(
                    [("original", q), ("corrected", alt)],
                    docs,
                    parents,
                    values,
                    target,
                    status,
                )
                uncertain = (
                    [set(ix[x]) for x in set(flatten(ids))]
                    if status == "ambiguous"
                    else []
                )
                for cap, packet in row.items():
                    base = set(packet["seen"])
                    missing = target - base
                    for arm, trial in packet["runs"].items():
                        path = trial["available"]
                        assert len(set(path)) == len(path)
                        pool = {k for u in path for k in (u, replies[u]) if k}
                        first = {k for u in path[:96] for k in (u, replies[u]) if k}
                        if missing:
                            for key in ("all", cat):
                                reach[cap, arm, key].update(
                                    incomplete=1,
                                    missing=len(missing),
                                    hit=len(missing & pool),
                                    top96=len(missing & first),
                                    any_hit=int(bool(missing & pool)),
                                    complete=int(missing <= pool),
                                    complete96=int(missing <= first),
                                )
                    for limit in SIZES:
                        comparison = {}
                        for arm in arms:
                            trial = packet["runs"][arm]
                            page = trial["results"][str(limit)]
                            seen, gap = verify(page, parents, groups, fees, base, limit)
                            activity[cap, limit, arm].update(
                                requests=1,
                                empty=int(not trial["available"]),
                                changed=int(
                                    set(page["more"])
                                    != set(
                                        packet["runs"]["ordinary"]["results"][
                                            str(limit)
                                        ]["more"]
                                    )
                                ),
                                new_sources=len(seen - base),
                                bytes=page["cost"],
                                new_gaps=int(bool(gap)),
                                pending=len(gap),
                                ambiguous_all=int(
                                    bool(uncertain)
                                    and all(v <= seen for v in uncertain)
                                ),
                            )
                            if reserve:
                                if arm in policy.SHARES:
                                    assert not gap
                                activity[cap, limit, arm].update(
                                    deferred=page.get("deferred", 0)
                                )
                            if not target:
                                continue
                            measures = {
                                "full": (len(seen & target), len(target)),
                                cat: (len(seen & target), len(target)),
                            }
                            for (version, m), panel in panels.items():
                                if panel:
                                    measures[version + "_" + m] = (
                                        sum(
                                            delivered(v, seen, {})
                                            for v in panel.values()
                                        ),
                                        len(panel),
                                    )
                            for metric, (hits, n) in measures.items():
                                coverage[cap, limit, arm, metric].update(
                                    n=1, complete=int(hits == n), hits=hits, required=n
                                )
                            comparison[arm] = int(target <= seen)
                        if target:
                            for arm, other in pairs:
                                delta = comparison[arm] - comparison[other]
                                changes[cap, limit, arm, other].update(
                                    won=int(delta > 0),
                                    lost=int(delta < 0),
                                    equal=int(delta == 0),
                                )
                                history[scope][f"{cap}+{limit}", arm, other] += delta
    assert not chats_by_id
    bootstrap(history, out)
    save(
        out / "activity.csv",
        [dict(cap=c, page=p, arm=a, **x) for (c, p, a), x in activity.items()],
    )
    save(
        out / "coverage.csv",
        [
            dict(cap=c, page=p, arm=a, metric=m, **x)
            for (c, p, a, m), x in coverage.items()
        ],
    )
    save(
        out / "changes.csv",
        [
            dict(cap=c, page=p, arm=a, control=b, **x)
            for (c, p, a, b), x in changes.items()
        ],
    )
    save(
        out / "reach.csv",
        [dict(cap=c, arm=a, metric=m, **x) for (c, a, m), x in reach.items()],
    )
    grade(out)
    baseline = {
        (v["stage"], v["cap"], v["source"]): v
        for v in json.loads((prior / "main/incidents.json").read_text())
        if v["arm"] == "ordinary"
    }
    rates = defaultdict(Counter)
    for v in json.loads((out / "incidents.json").read_text()):
        control = baseline[v["stage"], v["cap"], v["source"]]
        if v["arm"] == "ordinary":
            assert v["links"] == control["links"] and v["bytes"] == control["bytes"]
        rates[v["stage"], v["cap"], v["arm"]].update(
            requests=1,
            empty=int(not v["available"]),
            changed=int(v["links"] != control["links"]),
            abstain=int(v["decision"] is None),
        )
    save(
        out / "fiction.csv",
        [dict(stage=t, cap=c, arm=a, **x) for (t, c, a), x in rates.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
