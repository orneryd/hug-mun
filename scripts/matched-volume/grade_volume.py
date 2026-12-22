"""Audit sealed whole-row deliveries using the two existing rubric panels."""

import ast
import csv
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
from matching import COMPARE, REPEATS
from measure import save
from read_review import snapshot
from read_volume import ARMS
from report_volume import grade_reports


def run(s, previous, out):
    history = defaultdict(Counter)
    totals = defaultdict(Counter)
    delta = defaultdict(Counter)
    sizes = defaultdict(list)
    saved = defaultdict(Counter)
    details = defaultdict(Counter)
    draws = defaultdict(Counter)
    inputs = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for item in map(json.loads, f):
            scope = item["scope"]
            ts, meta = inputs.pop(scope)
            _, docs, parents, _, _groups, fees = snapshot(s, scope, ts)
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
            with np.load(out / "rows" / (scope + ".npz")) as z:
                data = dict(z)
            assert data["ids"].tolist() == list(docs)
            loc = {k: i for i, k in enumerate(docs)}
            charges = np.array([fees[k] for k in docs])

            for i, (cat, q, b) in enumerate(questions):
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
                    cited = [loc[k] for k in need]
                    sizes["cited_only"].append((int(charges[cited].sum()), len(cited)))
                    if data["kind"][i] != "none":
                        targets["ranged"] = items
                        if cat == "event_ordering":
                            targets["ordering_range"] = items
                if need and data["kind"][i] != "none":
                    samples = np.unpackbits(
                        data[f"draws{i}"], axis=2, count=len(docs)
                    ).astype(bool)
                    for j, arm in enumerate(COMPARE):
                        assert np.array_equal(samples[0, j], data[arm][i])
                        for rep in range(REPEATS):
                            got = samples[rep, j]
                            for category in ("all", cat):
                                draws[category, arm, rep].update(
                                    n=1,
                                    complete=int(got[cited].all()),
                                    hits=int(got[cited].sum()),
                                    replaced=int((data["broad"][i] & ~got).sum()),
                                )
                scores = {}
                for arm in ARMS:
                    got = data[arm][i]
                    sizes[arm].append((int(charges[got].sum()), int(got.sum())))
                    base = data["both"][i]
                    broad = data["broad"][i]
                    assert np.all(~base | got)
                    changed = got & ~base
                    removed = broad & ~got
                    if need:
                        ref = broad[cited]
                        now = got[cited]
                        for category in ("all", cat):
                            details[category, str(data["kind"][i]), arm].update(
                                n=1,
                                whole=int(got.all()),
                                complete=int(now.all()),
                                lost_lists=int(ref.all() and not now.all()),
                                changed_from_broad=int(not np.array_equal(got, broad)),
                                swapped_out=int(removed.sum()),
                                lost_cited=int((ref & ~now).sum()),
                                available=len(got),
                                rows=int(got.sum()),
                                remaining=int((~now).sum()),
                                expanded=int(changed.any()),
                                new_rows=int(changed.sum()),
                                new_bytes=int(charges[changed].sum()),
                            )
                        saved[arm].update(
                            n=1,
                            added=int((now & ~ref).sum()),
                            lost=int((ref & ~now).sum()),
                            closed_single=int(now.all() and (~ref).sum() == 1),
                            closed_multiple=int(now.all() and (~ref).sum() > 1),
                            uncited=int(got.sum() - now.sum()),
                        )
                    for m, sets in targets.items():
                        hits = sum(any(got[loc[k]] for k in group) for group in sets)
                        done = int(hits == len(sets))
                        scores[arm, m] = done
                        totals[m, arm].update(
                            n=1, complete=done, hits=hits, required=len(sets)
                        )
                for arm in ARMS:
                    for ctl in (
                        "both",
                        "broad",
                        "swapped",
                        "byte_equal",
                        "blind",
                        "other_only",
                    ):
                        if arm == ctl or (
                            ctl not in ("both", "broad")
                            and arm
                            != ("topic_only" if ctl == "other_only" else "broad")
                        ):
                            continue
                        for m in targets.keys() & {
                            "full",
                            "ranged",
                            "ordering_range",
                            "event_ordering",
                            "temporal_reasoning",
                            "summarization",
                            "original_phrase",
                            "corrected_phrase",
                            "original_literal",
                            "corrected_literal",
                        }:
                            diff = scores[arm, m] - scores[ctl, m]
                            delta[m, arm, ctl].update(
                                won=int(diff > 0), lost=int(diff < 0)
                            )
                            history[scope][m, arm, ctl] += diff
    assert not inputs and len(history) == 100
    bootstrap({k: {c: v[c] for c in sorted(delta)} for k, v in history.items()}, out)
    save(
        out / "coverage.csv",
        [dict(metric=m, arm=a, **v) for (m, a), v in totals.items()],
    )
    save(
        out / "changes.csv",
        [
            dict(metric=m, arm=a, control=c, **delta[m, a, c])
            for m, a, c in sorted(delta)
        ],
    )
    save(out / "citations.csv", [dict(arm=a, **v) for a, v in saved.items()])

    def distribution(a, rows):
        b, n = np.array(rows).T
        return {
            "arm": a,
            "questions": len(rows),
            "bytes": int(b.sum()),
            "messages": int(n.sum()),
            "median_bytes": np.median(b),
            "p95_bytes": int(np.percentile(b, 95, method="higher")),
            "max_bytes": int(max(b)),
            "median_messages": np.median(n),
            "over_288000": int(sum(b > 288000)),
        }

    save(out / "sizes.csv", [distribution(a, v) for a, v in sizes.items()])
    with (previous / "trial/coverage.csv").open() as f:
        for row in csv.DictReader(f):
            if row["arm"] in ("both", "dual", "broad"):
                for key, val in totals[row["metric"], row["arm"]].items():
                    assert int(row[key]) == val
    assert totals["full", "both"]["complete"] == 1691
    save(
        out / "routes.csv",
        [
            dict(category=c, mode=k, arm=a, **v)
            for (c, k, a), v in sorted(details.items())
        ],
    )
    save(
        out / "draws.csv",
        [dict(panel=c, arm=a, rep=r, **v) for (c, a, r), v in sorted(draws.items())],
    )
    grade_reports(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
