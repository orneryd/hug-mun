"""Score frozen reads. Require source-local offsets even for partial credit."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import LIMITS, wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from inventory import addresses
from measure import save
from measure_fields import literals
from measured_spans import tokenize
from page import Reader
from read_slot import WORD

from reports_span import reports
from span_index import ARMS, excerpt


def occurrences(text):
    for l, r, unit, value, _ in tokenize(text):
        yield "literal", (unit, value), l, r
    tokens = list(WORD.finditer(text))
    for i in range(len(tokens) - 3):
        z = tokens[i : i + 4]
        yield "phrase", tuple(m[0].casefold() for m in z), z[0].start(), z[-1].end()


def targets(tasks, required, docs, parents):
    labels = {
        v: {(m, t) for text in q["rubric"] for m, t, _, _ in occurrences(text)}
        for v, q in tasks
    }
    exclude = {("literal", x) for x in literals([tasks[0][1]["question"]])}
    for text in [tasks[0][1]["question"]] + [
        docs[k]["content"] for k in required if k not in parents
    ]:
        exclude.update((m, t) for m, t, _, _ in occurrences(text))
    wanted = set.union(*labels.values()) - exclude
    matches = defaultdict(list)
    for k in required:
        if k in parents:
            for m, t, l, r in occurrences(docs[k]["content"]):
                if (m, t) in wanted:
                    matches[m, t].append((k, l, r))
    return {
        (v, m): {
            t: xs
            for (kind, t), xs in matches.items()
            if kind == m and (m, t) in labels[v]
        }
        for v in labels
        for m in ("literal", "phrase")
    }


def delivered(locations, whole, partial):
    return any(
        k in whole or (k in partial and partial[k][0] <= l and r <= partial[k][1])
        for k, l, r in locations
    )


def verify(row, records, parents, prices, cap):
    opened = set(row["opened"])
    partial = {k: (l, r) for k, l, r in row["spans"]}
    assert len(opened) == len(row["opened"]) and len(partial) == len(row["spans"])
    cost = 0
    for k, (l, r) in partial.items():
        body = excerpt(records[k], parents[k], l, r)
        decoded = json.loads(body)
        assert decoded == [*records[k][:-1], parents[k], l, r, records[k][-1][l:r]]
        cost += len(body)
    assert cost == row["preview"]
    assert cost + sum(prices[k] for k in opened) == row["bytes"] <= cap
    return opened, partial


def evaluate(s, out, *, modes=ARMS, allowances=None, may_add_starters=()):
    data = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    miss = defaultdict(Counter)
    totals = defaultdict(Counter)
    costs = defaultdict(Counter)
    hist = defaultdict(Counter)
    counts = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            scope = graph["scope"]
            ts, meta = data.pop(scope)
            reader = Reader(s / "chain-reader-v1/final/chains", scope)
            parents = {
                a: u for u, a in zip(reader.keys, reader.replies, strict=True) if a
            }
            index, docs = addresses(ts)
            records = {
                k: [k, t["role"], t["time_anchor"], t["content"]]
                for k, t in docs.items()
            }
            prices = {k: len(wire(r)) for k, r in records.items()}
            fields = defaultdict(set)
            for x in graph["values"]:
                fields[x[0]].add(tuple(x[3:5]))
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            reads = json.loads((out / "results" / (scope + ".json")).read_text())
            for (cat, q, alt), turn in zip(tasks, reads, strict=True):
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, refs = sources(ids, index)
                counts[status] += 1
                versions = [("original", q), ("corrected", alt)]
                need = (
                    {index[v][0] for v in flatten(ids)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                panels = {}
                if status == "nonuser":
                    panels = targets(versions, need, docs, parents)
                if status == "valid":
                    possible = set().union(*(fields[x] for x in refs)) - literals(
                        [q["question"]]
                    )
                    for v, t in versions:
                        panels[v, "user_literal"] = {
                            val: [
                                (k, 0, len(records[k][-1]))
                                for k in refs
                                if val in fields[k]
                            ]
                            for val in possible & literals(t["rubric"])
                        }
                for cap in LIMITS:
                    arms = turn[str(cap)]
                    visible = {}
                    for arm in modes:
                        p = arms[arm]
                        extra = allowances[arm] if allowances else 0
                        full, partial = verify(p, records, parents, prices, cap + extra)
                        if arm == "protected":
                            starters = full - parents.keys()
                        if arm in may_add_starters:
                            assert starters <= full - parents.keys()
                        else:
                            assert full - parents.keys() == starters
                        c = costs[cap, arm]
                        c.update(
                            n=1,
                            bytes=p["bytes"],
                            full=len(full),
                            preview_bytes=p["preview"],
                            previews=len(partial),
                            reads_with_previews=int(bool(partial)),
                            reopened=len(full & partial.keys()),
                            abstentions=int(cat == "abstention"),
                            whole_history=int(len(full) == len(docs)),
                        )
                        if not need:
                            continue
                        visible[arm] = {
                            ("both", "complete_sources"): (
                                len(need),
                                len(need & full),
                                0,
                            )
                        }
                        if status == "nonuser":
                            visible[arm]["both", "reply_sets"] = visible[arm][
                                "both", "complete_sources"
                            ]
                            visible[arm]["both", "address_only"] = (
                                len(need),
                                len(need & (full | partial.keys())),
                                0,
                            )
                        for key, panel in panels.items():
                            if panel:
                                got = sum(
                                    delivered(locations, full, partial)
                                    for locations in panel.values()
                                )
                                full_hits = sum(
                                    delivered(locations, full, {})
                                    for locations in panel.values()
                                )
                                if allowances and key[1] != "user_literal":
                                    at_address = sum(
                                        any(
                                            k in full or k in partial
                                            for k, _, _ in hits
                                        )
                                        for hits in panel.values()
                                    )
                                    assert got <= at_address <= len(panel)
                                    miss[cap, arm, *key].update(
                                        targets=len(panel),
                                        found=got,
                                        wrong_part=at_address - got,
                                        absent=len(panel) - at_address,
                                        complete_addresses=int(
                                            at_address == len(panel)
                                        ),
                                        complete_details=int(got == len(panel)),
                                    )
                                visible[arm][key] = (len(panel), got, got - full_hits)
                    for arm, metrics in visible.items():
                        for (v, name), (n, got, extra) in metrics.items():
                            control = (
                                "full"
                                if allowances and allowances[arm]
                                else "protected"
                            )
                            before = visible[control][v, name][1] == n
                            hit = got == n
                            totals[cap, arm, v, name].update(
                                n=1,
                                targets=n,
                                found=got,
                                from_preview=extra,
                                complete=int(hit),
                                won=int(hit and not before),
                                lost=int(before and not hit),
                            )
                            hist[scope][cap, arm, v + "_" + name] += int(hit) - int(
                                before
                            )
    assert (
        not data
        and counts["valid"] == 1444
        and counts["nonuser"] == 289
        and sum(counts.values()) == 2000
    )
    assert all(x["n"] == 2000 and x["abstentions"] == 200 for x in costs.values())
    assert all(
        x["n"] == 379 and x["targets"] == 503
        for (*_, metric), x in totals.items()
        if metric == "user_literal"
    )
    save(
        out / "metrics.csv",
        [
            dict(cap=b, arm=a, version=v, metric=m, **x)
            for (b, a, v, m), x in totals.items()
        ],
    )
    save(out / "cost.csv", [dict(cap=b, arm=a, **x) for (b, a), x in costs.items()])
    if allowances:
        save(
            out / "misses.csv",
            [
                dict(cap=b, arm=a, version=v, metric=m, **x)
                for (b, a, v, m), x in miss.items()
            ],
        )
    columns = sorted(set().union(*(set(v) for v in hist.values())))
    bootstrap({k: {col: row[col] for col in columns} for k, row in hist.items()}, out)


if __name__ == "__main__":
    scratch, native, out = map(Path, sys.argv[1:])
    evaluate(scratch, out)
    reports(native, out)
