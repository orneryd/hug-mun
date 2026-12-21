"""Use citation addresses and rubrics only on sealed delivery matrices."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from evaluate_events import panels_for
from grade_cursor import bootstrap
from inventory import addresses
from measure import save
from read_review import snapshot
from score_speakers import verify

from reply_paths import ARMS, PAGES


def run(s, out, prior=None):
    if prior:
        from continue_paths import POLICIES

        arms = POLICIES
        controls = ("reports", "ordinary")
        pages = PAGES + 1
    else:
        arms = ARMS
        controls = ("reports", "direct")
        pages = PAGES
    history = defaultdict(Counter)
    totals = defaultdict(Counter)
    delta = defaultdict(Counter)
    deliveries = defaultdict(Counter)
    reach = defaultdict(Counter)
    inputs = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for item in map(json.loads, f):
            scope = item["scope"]
            ts, meta = inputs.pop(scope)
            _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
            ix, _ = addresses(ts)
            values = defaultdict(list)
            for k, *rest in item["values"]:
                values[k].append(rest)
            newer = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            questions = [
                (cat, q, b)
                for cat, qs in ast.literal_eval(meta).items()
                for q, b in zip(qs, newer[cat], strict=True)
            ]
            with np.load(out / "depth" / (scope + ".npz")) as z:
                data = dict(z)
            assert data["ids"].tolist() == list(docs)
            loc = {k: i for i, k in enumerate(docs)}
            charges = np.array([fees[k] for k in docs])
            walks = json.loads(
                ((prior or out) / "walks" / (scope + ".json")).read_text()
            )["reads"]
            for i, ((cat, q, b), walk) in enumerate(zip(questions, walks, strict=True)):
                raw = q.get("source_chat_ids")
                assert (
                    raw == b.get("source_chat_ids") and q["question"] == b["question"]
                )
                status, _ = sources(raw, ix)
                need = (
                    {ix[x][0] for x in flatten(raw)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                panels = panels_for(
                    [("original", q), ("corrected", b)],
                    docs,
                    parents,
                    values,
                    need,
                    status,
                )
                targets = {
                    v + "_" + m: [{k for k, *_ in rows} for rows in panel.values()]
                    for (v, m), panel in panels.items()
                    if panel
                }
                if need:
                    items = [{k} for k in sorted(need)]
                    targets.update(full=items)
                    targets[cat] = items
                    targets[
                        "has_reply" if need.intersection(parents) else "user_only"
                    ] = items
                baseline = data["reports"][i]
                missing = {k for k in need if baseline[loc[k]] > pages}
                for name in ("direct", "window", "guided", "pool"):
                    hits = missing.intersection(walk[name])
                    reach[name].update(
                        missing=len(missing),
                        replies=len(missing.intersection(parents)),
                        found=len(hits),
                        sets=int(bool(missing)),
                        possible=int(bool(missing) and hits == missing),
                    )
                for arm in arms:
                    depth = data[arm][i]
                    cost = data[arm + "cost"][i]
                    assert np.array_equal(depth == 0, baseline == 0)
                    buffered = verify(depth, cost, charges, parents, groups, loc)
                    deliveries[arm].update(
                        questions=1,
                        bytes=int(cost.sum()),
                        whole=int(np.all(depth <= pages)),
                        messages=int(np.sum(depth <= pages)),
                        buffered=buffered,
                        unscored=int(not need),
                    )
                    for m, sets in targets.items():

                        def score(d, sets=sets, loc=loc):
                            return sum(
                                any(d[loc[k]] <= pages for k in group) for group in sets
                            )

                        hits = score(depth)
                        done = int(hits == len(sets))
                        totals[m, arm].update(
                            n=1, complete=done, hits=hits, required=len(sets)
                        )
                        if m in (
                            "full",
                            "original_literal",
                            "original_phrase",
                            "event_ordering",
                            "summarization",
                            "has_reply",
                        ):
                            for ctl in controls:
                                if arm == ctl:
                                    continue
                                diff = done - int(score(data[ctl][i]) == len(sets))
                                delta[m, arm, ctl].update(
                                    won=int(diff > 0), lost=int(diff < 0)
                                )
                                history[scope][m, arm, ctl] += diff
    assert not inputs and len(history) == 100
    # The bootstrap enumerates the first history's keys. Include all metrics
    # even when a particular history lacks a panel.
    for v in history.values():
        for key in delta:
            v[key] += 0
    bootstrap(history, out)
    save(
        out / "coverage.csv",
        [dict(metric=m, arm=a, **v) for (m, a), v in totals.items()],
    )
    save(
        out / "changes.csv",
        [dict(metric=m, arm=a, control=c, **v) for (m, a, c), v in delta.items()],
    )
    save(out / "delivery.csv", [dict(arm=a, **v) for a, v in deliveries.items()])
    save(out / "reach.csv", [dict(route=a, **v) for a, v in reach.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
