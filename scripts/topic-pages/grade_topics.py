"""Grade only sealed pages. Separate missing replies from missing user evidence."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from grade_spans import delivered, targets
from incident_cursor import grade
from inventory import addresses
from measure import save
from measure_fields import literals
from page import Reader
from prefix_limits import limits

from reallocate import POLICIES, RATES, prefix, restrict
from topics import ARMS, CAP, DEPTH, END, PAGE


def cuts(base, pages, fees, total):
    assert len(pages) == END - DEPTH
    for page in pages:
        assert sum(fees[k] for k in page) <= PAGE
    order = base["opened"] + [k for page in pages for k in page]
    assert len(order) == len(set(order))
    cost = sum(fees[k] for k in order)
    assert sum(fees[k] for k in base["opened"]) == base["bytes"]
    assert cost <= int(CAP) + END * PAGE
    yield from limits(order, fees, total)
    yield 100, set(order), cost


def recuts(pages, stored, fees, total, parents):
    for rate in RATES:
        baseline = restrict(pages, fees, total * rate // 100)
        rows = stored[str(rate)]
        seen = set()
        used = 0
        for old, more in zip(baseline, rows, strict=True):
            assert all(k in parents for k in more)
            page = [k for k in old if k not in parents] + more
            assert len(page) == len(set(page)) and seen.isdisjoint(page)
            cost = sum(fees[k] for k in page)
            assert cost <= sum(fees[k] for k in old)
            seen.update(page)
            used += cost
        assert used * 100 <= total * rate
        yield rate, seen, used


def run(s, prior, out, main=None, *, policies=POLICIES):
    arms = policies if main else ARMS
    data = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    stats, metrics, access, hist = [defaultdict(Counter) for _ in range(4)]
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            scope = g["scope"]
            ts, meta = data.pop(scope)
            index, docs = addresses(ts)
            fees = {
                k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
                for k, t in docs.items()
            }
            total = sum(fees.values())
            name = scope + ".json"
            reader = Reader(s / "chain-reader-v1/final/chains", scope)
            parents = {
                a: u for u, a in zip(reader.keys, reader.replies, strict=True) if a
            }
            values = defaultdict(set)
            for x in g["values"]:
                values[x[0]].add(tuple(x[3:5]))
            groups = json.loads((out / "index" / name).read_text())["groups"]
            first = json.loads((prior / "results" / name).read_text())
            pages = json.loads((out / "pages" / name).read_text())
            if main:
                traces = json.loads((prior / "traces" / name).read_text())
                batches = json.loads((main / "pages" / name).read_text())
                originals = [
                    prefix(t[CAP]) + b["wide"]
                    for t, b in zip(traces, batches, strict=True)
                ]
            else:
                originals = [None] * len(first)
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            for (cat, q, alt), before, paths, original in zip(
                tasks, first, pages, originals, strict=True
            ):
                assert set(paths) == set(arms)
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, refs = sources(ids, index)
                need = (
                    {index[i][0] for i in flatten(ids)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                choices = (
                    [set(index[i]) for i in set(flatten(ids)) if index.get(i)]
                    if status == "ambiguous"
                    else []
                )
                versions = [("original", q), ("corrected", alt)]
                panels = {}
                if status == "nonuser":
                    panels = targets(versions, need, docs, parents)
                if status == "valid":
                    possible = set.union(*(values[k] for k in refs)) - literals(
                        [q["question"]]
                    )
                    for v, item in versions:
                        panels[v, "user_literal"] = {
                            val: [(k, 0, 0) for k in refs if val in values[k]]
                            for val in possible & literals(item["rubric"])
                        }
                required_groups = {groups[k] for k in need}
                observed = {}
                repacked = {}
                for arm in arms:
                    series = (
                        recuts(original, paths[arm], fees, total, parents)
                        if main
                        else cuts(before[CAP]["full"], paths[arm], fees, total)
                    )
                    for rate, seen, used in series:
                        if main and arm == "wide":
                            assert seen == {
                                k
                                for page in restrict(
                                    original, fees, total * rate // 100
                                )
                                for k in page
                            }
                        access[rate, arm].update(
                            n=1,
                            bytes=used,
                            opened=len(seen),
                            whole=int(len(seen) == len(fees)),
                            ambiguous=int(bool(choices)),
                            all_alternatives=int(
                                bool(choices) and all(c <= seen for c in choices)
                            ),
                            any_alternative=int(
                                bool(choices) and all(c & seen for c in choices)
                            ),
                        )
                        if not need:
                            continue
                        ok = int(need <= seen)
                        if arm == "wide":
                            observed[rate] = ok
                        missing = need - seen
                        seen_groups = {groups[k] for k in seen}
                        covered = int(required_groups <= seen_groups)
                        for group in ("all", cat, status):
                            stats[rate, arm, group].update(
                                n=1,
                                complete=ok,
                                got=len(need & seen),
                                needed=len(need),
                                bytes=used,
                                covered=covered,
                                reply_only=int(
                                    bool(missing) and all(k in parents for k in missing)
                                ),
                                missed_replies=sum(k in parents for k in missing),
                                won=int(ok > observed[rate]),
                                lost=int(ok < observed[rate]),
                            )
                        if arm == "size":
                            repacked[rate] = ok
                        if arm != "wide":
                            for group in ("all", "summarization", "event_ordering"):
                                if main and arm != "size":
                                    hist[scope][rate, arm + "_" + group, "size"] += (
                                        ok - repacked[rate]
                                    ) * int(group in ("all", cat))
                                hist[scope][rate, arm + "_" + group, "wide"] += (
                                    ok - observed[rate]
                                ) * int(group in ("all", cat))
                        for (version, metric), panel in panels.items():
                            if panel:
                                got = sum(
                                    delivered(loc, seen, {}) for loc in panel.values()
                                )
                                metrics[rate, arm, version, metric].update(
                                    n=1,
                                    complete=int(got == len(panel)),
                                    found=got,
                                    targets=len(panel),
                                )
    assert not data
    assert all(d["n"] == 1733 for (_, _, g), d in stats.items() if g == "all")
    for file, fields, rows in [
        ("sources", "percent arm group", stats),
        ("details", "percent arm version metric", metrics),
        ("access", "percent arm", access),
    ]:
        save(
            out / (file + ".csv"),
            [
                dict(zip(fields.split(), key, strict=True), **row)
                for key, row in rows.items()
            ],
        )
    bootstrap(hist, out)
    grade(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
