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
from examples import NOTES
from fiction import police
from grade_cursor import bootstrap
from inventory import addresses
from measure import save
from read_review import snapshot
from reports import table
from retrieve_open import ARMS


def run(s, joint, out):
    history = defaultdict(Counter)
    totals = defaultdict(Counter)
    delta = defaultdict(Counter)
    sizes = defaultdict(list)
    saved = defaultdict(Counter)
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
            assert np.array_equal(charges, data["fees"])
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
                if need:
                    cited = [loc[k] for k in need]
                    sizes["cited_only"].append((int(charges[cited].sum()), len(cited)))
                    ref = data["tight"][i, cited]
                scores = {}
                for arm in ARMS:
                    got = data[arm][i]
                    sizes[arm].append((int(charges[got].sum()), int(got.sum())))
                    if need:
                        now = got[cited]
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
                    for ctl in ("tight", "open"):
                        if arm == ctl:
                            continue
                        for m in targets.keys() & {
                            "full",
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
    with (joint / "trial/coverage.csv").open() as f:
        for row in csv.DictReader(f):
            if row["arm"] in ("tight", "joint"):
                for key, val in totals[row["metric"], row["arm"]].items():
                    assert int(row[key]) == val
    assert totals["full", "archive"]["complete"] == 1733
    police.grade(out)
    labels = table(NOTES / "routes-key.csv")
    audits = defaultdict(Counter)
    for r in police.load(out / "incidents.json"):
        src = r["source"]
        links = r["links"]
        assert r["decision"] is None
        audits[r["stage"], r["cap"], r["arm"]].update(
            views=1,
            withheld=1,
            ambiguous=sum(bool(o) for _, o, _ in links.values()),
            opposed=sum(len(set(o)) > 1 for _, o, _ in links.values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[src]["entity"] for k in links
            ),
            context=len(r["relays"]),
            cross_context=sum(
                labels[k]["entity"] != labels[src]["entity"] for k in r["relays"]
            ),
        )
    save(
        out / "report_audit.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in audits.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
