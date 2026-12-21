"""Grade sealed follow-ups. Every restoration and final dispute set is rechecked."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import LIMITS, wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from evaluate_events import panels_for
from grade_cursor import bootstrap
from grade_spans import delivered
from inventory import addresses
from measure import save

from read_review import snapshot
from review import ARMS, PAGE, inspect, required, restore


def assess(page, state, parents, groups, fees, docs, arm):
    partial, full, need, related, _gaps = state
    added = page["more"]
    assert full.isdisjoint(added) and len(added) == len(set(added))
    seen = full.union(added)
    left = {k: v for k, v in partial.items() if k not in seen}
    touched = need | required(added, parents, groups)
    missing = {k for c in touched for k in c} - seen
    header = page["header"]
    if header != ["overflow"]:
        assert set(header[1]) == missing
        assert set(header[3]) == left.keys()
        assert header[0] == (
            "need_sources" if missing else "disputed" if touched else "unverified"
        )
        assert header[2] == (
            [list(p) for p in related] if arm in ("review", "patch") else []
        )
    else:
        assert not added
    spent = len(wire(header))
    for k in added:
        amount = fees[k]
        if k in partial and arm == "patch":
            amount = min(
                amount, len(restore([k, None, None, docs[k]["content"]], partial[k]))
            )
        spent += amount
    assert spent == page["cost"] <= PAGE
    return seen, left, touched, missing


def run(s, prior, out, initial=None):
    from complete_review import EXTRA, demand

    extra = defaultdict(Counter)
    follow = initial is not None
    arms = ("ordinary", *EXTRA) if follow else ("initial", *ARMS)
    comparisons = (
        [(a, "ordinary") for a in EXTRA]
        if follow
        else [
            ("disputes", "ordinary"),
            ("guided", "disputes"),
            ("review", "ordinary"),
            ("patch", "ordinary"),
            ("patch", "review"),
        ]
    )
    stats = defaultdict(Counter)
    shifts = defaultdict(Counter)
    audit = defaultdict(Counter)
    hist = defaultdict(Counter)
    scopes = {scope: (ts, meta) for scope, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            scope = graph["scope"]
            name = scope + ".json"
            ts, meta = scopes.pop(scope)
            ix, _ = addresses(ts)
            _, docs, parents, actions, groups, fees = snapshot(s, scope, ts)
            values = defaultdict(list)
            for k, *v in graph["values"]:
                values[k].append(v)
            raw = json.loads((prior / "results" / name).read_text())
            links, pages = json.loads(((initial or out) / "pages" / name).read_text())
            plans = json.loads((out / "pages" / name).read_text()) if follow else []
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            for i, ((cat, q, alt), source, packet) in enumerate(
                zip(tasks, raw, pages, strict=True)
            ):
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
                choices = (
                    [set(ix[x]) for x in set(flatten(ids))]
                    if status == "ambiguous"
                    else []
                )
                panels = panels_for(
                    [("original", q), ("corrected", alt)],
                    docs,
                    parents,
                    values,
                    target,
                    status,
                )
                for cap in LIMITS:
                    first = source[str(cap)]["notice"]
                    state = inspect(first, parents, groups, links, docs, actions)
                    partial, full, need, related, gaps = state
                    missing0 = {x for c in need for x in c} - full
                    result = {}
                    for arm in arms:
                        if arm == "initial":
                            seen, left, touched, missing = full, partial, need, missing0
                            cost = overflow = 0
                        else:
                            page = packet[str(cap)]["ordinary" if follow else arm]
                            seen, left, touched, missing = assess(
                                page, state, parents, groups, fees, docs, arm
                            )
                            cost = page["cost"]
                            overflow = int(page["header"] == ["overflow"])
                        if follow and arm != "ordinary":
                            item = plans[i][str(cap)][arm]
                            keys, expected = demand(state, page, parents, groups, arm)
                            assert item["add"] == keys and not seen.intersection(keys)
                            n = item["pages"]
                            assert n == (item["bytes"] + PAGE - 1) // PAGE
                            details = extra[cap, arm]
                            details.update(
                                requests=int(n > 0),
                                calls=n,
                                bytes=item["bytes"],
                                records=len(keys),
                                patches=item["patched"],
                                multi=int(n > 1),
                                open_after_one=int(bool(missing) and n > 1),
                            )
                            details["maximum"] = max(details["maximum"], n)
                            cost += item["bytes"]
                            seen.update(keys)
                            left = {k: v for k, v in left.items() if k not in seen}
                            touched = required(seen.union(left), parents, groups)
                            missing = {k for group in touched for k in group} - seen
                            assert not missing and touched == expected
                            if arm != "conflicts":
                                assert not left
                        have = seen.union(left)
                        ok = int(bool(need) and missing0 <= seen)
                        audit[cap, arm].update(
                            questions=1,
                            extra_bytes=cost,
                            overflow=overflow,
                            affected=int(bool(need)),
                            all_initial=ok,
                            initial_unread=int(bool(missing0)),
                            initial_gap=len(missing0 - seen),
                            final_affected=int(bool(touched)),
                            final_open=int(bool(missing)),
                            final_gap=len(missing),
                            extra_challenges=len(touched - need),
                            pairs=len(related),
                            paired=sum(set(p) <= seen for p in related),
                            remaining_partial=len(left),
                            revision_outside=sum(gaps[k][0] for k in left),
                            qualifier_outside=sum(gaps[k][1] for k in left),
                            predicates_outside=sum(gaps[k][2] for k in left),
                            all_options=int(
                                bool(choices) and all(o <= seen for o in choices)
                            ),
                            one_each=int(
                                bool(choices) and all(o & seen for o in choices)
                            ),
                            mapped_rows=len(have) if target else 0,
                            uncited=len(have - target) if target else 0,
                        )
                        row = {"initial_disputes": ok}
                        if target:
                            measures = {
                                "full": (len(target & seen), len(target)),
                                cat: (len(target & seen), len(target)),
                                "addresses": (len(target & have), len(target)),
                            }
                            for (v, m), panel in panels.items():
                                if panel:
                                    measures[v + "_" + m] = (
                                        sum(
                                            delivered(loc, seen, left)
                                            for loc in panel.values()
                                        ),
                                        len(panel),
                                    )
                            for metric, (got, n) in measures.items():
                                win = int(got == n)
                                stats[cap, arm, metric].update(
                                    n=1, complete=win, hits=got, required=n
                                )
                                row[metric] = win
                        result[arm] = row
                    for arm, other in comparisons:
                        for metric, v in result[arm].items():
                            delta = v - result[other][metric]
                            shifts[cap, arm, other, metric].update(
                                won=int(delta > 0),
                                lost=int(delta < 0),
                                equal=int(delta == 0),
                            )
                            hist[scope][cap, arm + "_" + metric, other] += (
                                v - result[other][metric]
                            )
    if follow:
        save(
            out / "transfer.csv",
            [dict(cap=c, arm=a, **x) for (c, a), x in extra.items()],
        )
    save(
        out / "changes.csv",
        [
            dict(cap=c, arm=a, control=o, metric=m, **x)
            for (c, a, o, m), x in shifts.items()
        ],
    )
    assert not scopes
    keys = sorted({k for v in hist.values() for k in v})
    bootstrap({s: Counter({k: v[k] for k in keys}) for s, v in hist.items()}, out)
    save(
        out / "coverage.csv",
        [dict(cap=c, arm=a, metric=m, **r) for (c, a, m), r in stats.items()],
    )
    save(out / "review.csv", [dict(cap=c, arm=a, **r) for (c, a), r in audit.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
