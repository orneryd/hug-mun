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
from read_bridges import ARMS
from read_review import snapshot
from reports import table


def run(s, previous, out):
    history = defaultdict(Counter)
    totals = defaultdict(Counter)
    delta = defaultdict(Counter)
    sizes = defaultdict(list)
    saved = defaultdict(Counter)
    details = defaultdict(Counter)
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
                    ref = data["resume"][i, cited]
                scores = {}
                for arm in ARMS:
                    got = data[arm][i]
                    sizes[arm].append((int(charges[got].sum()), int(got.sum())))
                    assert np.all(~data["resume"][i] | got)
                    changed = got & ~data["resume"][i]
                    if need:
                        now = got[cited]
                        for category in ("all", cat):
                            details[category, str(data["kind"][i]), arm].update(
                                n=1,
                                whole=int(got.all()),
                                complete=int(now.all()),
                                won=int(now.all() and not ref.all()),
                                partial_gain=int(
                                    not got.all() and now.all() and not ref.all()
                                ),
                                added=int((now & ~ref).sum()),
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
                    for ctl in ("resume", "both"):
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
    with (previous / "trial/coverage.csv").open() as f:
        for row in csv.DictReader(f):
            if row["arm"] == "resume":
                for key, val in totals[row["metric"], row["arm"]].items():
                    assert int(row[key]) == val
    assert totals["full", "resume"]["complete"] == 1683
    save(
        out / "routes.csv",
        [
            dict(category=c, mode=k, arm=a, **v)
            for (c, k, a), v in sorted(details.items())
        ],
    )
    police.grade(out)
    labels = table(NOTES / "routes-key.csv")
    audits = defaultdict(Counter)
    originals = {
        (r["stage"], r["source"]): r
        for r in police.load(previous / "trial/incidents.json")
        if r["arm"] == "open"
    }
    for r in police.load(out / "incidents.json"):
        src = r["source"]
        links = r["links"]
        assert r["decision"] is None
        prior = originals[r["stage"], src]
        assert links == prior["links"]
        added = set(r["relays"]) - set(prior["relays"])
        lost = set(prior["relays"]) - set(r["relays"])
        audits[r["stage"], r["cap"], r["arm"]].update(
            views=1,
            paths=r.get("bridges", 0),
            added=len(added),
            lost=len(lost),
            wrong_added=sum(
                labels[k]["entity"] != labels[src]["entity"] for k in added
            ),
            wrong_lost=sum(labels[k]["entity"] != labels[src]["entity"] for k in lost),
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
