"""Score a frozen selection against both rubrics. A pointer alone never earns span credit."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import LIMITS
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from grade_spans import delivered, targets
from incident_cursor import grade
from inventory import addresses
from measure import save
from measure_fields import literals
from page import Reader

from compact import ARMS


def panels_for(versions, docs, parents, observations, need, status):
    if status == "nonuser":
        return targets(versions, need, docs, parents)
    if status != "valid":
        return {}
    lookup = defaultdict(list)
    for k in sorted(need):
        for a, b, unit, value, *_ in observations[k]:
            assert 0 <= a < b <= len(docs[k]["content"])
            lookup[unit, value].append((k, a, b))
    possible = set(lookup) - literals([versions[0][1]["question"]])
    return {
        (v, "user_literal"): {
            val: lookup[val] for val in possible & literals(item["rubric"])
        }
        for v, item in versions
    }


def evaluate(s, out, *, follow=False):
    arms = ARMS
    target = "context"
    controls = ("single", "whole", "event", "protect")
    changes = defaultdict(Counter)
    if follow:
        from substitute import ARMS as extended

        arms = extended
        target = "indexed"
        controls = ("review", "whole", "users", "fixed", "notice")
    stats = defaultdict(Counter)
    counts = defaultdict(Counter)
    hist = defaultdict(Counter)
    inputs = {scope: (turns, meta) for scope, turns, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            scope = g["scope"]
            ts, meta = inputs.pop(scope)
            index, docs = addresses(ts)
            r = Reader(s / "chain-reader-v1/final/chains", scope)
            parents = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
            fields = defaultdict(list)
            for key, *obs in g["values"]:
                fields[key].append(obs)
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            packets = json.loads((out / "results" / (scope + ".json")).read_text())
            for (cat, q, alt), packet in zip(tasks, packets, strict=True):
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, _ = sources(ids, index)
                need = (
                    {index[i][0] for i in flatten(ids)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                choices = (
                    [set(index[i]) for i in set(flatten(ids))]
                    if status == "ambiguous"
                    else []
                )
                panels = panels_for(
                    [("original", q), ("corrected", alt)],
                    docs,
                    parents,
                    fields,
                    need,
                    status,
                )
                for cap in LIMITS:
                    for cut in (24, 96, None):
                        decisions = {}
                        for arm in arms:
                            rows = packet[str(cap)][arm][:cut]
                            full = {k for k, _, span in rows if span is None}
                            partial = {
                                k: span for k, _, span in rows if span is not None
                            }
                            seen = full.union(partial)
                            price = sum(v for _, v, _ in rows)
                            assert (
                                price <= cap
                                and len(rows) == len(seen)
                                and seen <= docs.keys()
                            )
                            group = (cap, cut or "all", arm)
                            counts[group].update(
                                n=1,
                                charged=price,
                                rows=len(rows),
                                partial=len(partial),
                                extras=len(seen - need) if need else 0,
                                mapped_rows=len(rows) if need else 0,
                                all_options=int(
                                    bool(choices) and all(o <= seen for o in choices)
                                ),
                                any_each=int(
                                    bool(choices) and all(o & seen for o in choices)
                                ),
                            )
                            if not need:
                                continue
                            results = {
                                ("both", "full"): (len(need & full), len(need)),
                                ("both", "addresses"): (len(need & seen), len(need)),
                            }
                            if status == "nonuser":
                                results["both", "reply_addresses"] = (
                                    len(need & seen),
                                    len(need),
                                )
                            if cat in ("summarization", "event_ordering"):
                                results["both", cat] = len(need & seen), len(need)
                            for metric, values in panels.items():
                                if values:
                                    results[metric] = (
                                        sum(
                                            delivered(loc, full, partial)
                                            for loc in values.values()
                                        ),
                                        len(values),
                                    )
                            decisions[arm] = {}
                            for metric, (got, total) in results.items():
                                ok = int(got == total)
                                decisions[arm][metric] = ok
                                stats[group + metric].update(
                                    n=1, complete=ok, hits=got, required=total
                                )
                        if need and cut is None:
                            for other in controls:
                                for (v, m), ok in decisions[target].items():
                                    hist[scope][
                                        cap, target + "_" + v + "_" + m, other
                                    ] += ok - decisions[other][v, m]
                            if follow:
                                for alternative in (
                                    "indexed",
                                    "users",
                                    "fixed",
                                    "notice",
                                ):
                                    for (v, m), ok in decisions[alternative].items():
                                        old = decisions["review"][v, m]
                                        changes[cap, alternative, v, m].update(
                                            won=int(ok > old), lost=int(ok < old)
                                        )
    if follow:
        save(
            out / "changes.csv",
            [
                dict(cap=c, arm=a, version=v, metric=m, **r)
                for (c, a, v, m), r in changes.items()
            ],
        )
    # Zero differences are needed for histories with no relevant question.
    assert not inputs
    keys = sorted({key for h in hist.values() for key in h})
    bootstrap(
        {scope: Counter({k: h[k] for k in keys}) for scope, h in hist.items()}, out
    )
    save(
        out / "coverage.csv",
        [
            dict(cap=c, cut=n, arm=a, version=v, metric=m, **x)
            for (c, n, a, v, m), x in stats.items()
        ],
    )
    save(
        out / "cost.csv",
        [dict(cap=c, cut=n, arm=a, **x) for (c, n, a), x in counts.items()],
    )
    grade(out)
    with (s / "reply-spans-v1/main/metrics.csv").open() as f:
        for row in csv.DictReader(f):
            if row["arm"] != "protected" or row["metric"] not in (
                "complete_sources",
                "literal",
                "phrase",
                "user_literal",
            ):
                continue
            key = (
                int(row["cap"]),
                "all",
                "whole",
                row["version"],
                row["metric"].replace("complete_sources", "full"),
            )
            got = stats[key]
            assert [got[k] for k in ("n", "complete", "hits", "required")] == [
                int(row[k]) for k in ("n", "complete", "found", "targets")
            ], key


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:3]), follow=sys.argv[3:] == ["--follow"])
