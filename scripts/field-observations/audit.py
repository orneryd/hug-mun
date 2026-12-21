"""Only read rubric and fixture keys after both retrieval passes are sealed."""

import ast
import csv
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assess import interval
from dialogue_pack import chats
from dual_pack import sources
from grade import clocks
from measure import save, sha
from measured_spans import tokenize
from reply_score import tables


def tokens(lines):
    return {(u, v) for line in lines for _, _, u, v, _ in tokenize(line)}


def fiction(notes, out):
    clocks(notes, out)
    root = notes / "temporal-agreement"
    with (root / "reports.csv").open() as f:
        reports = {r["id"]: r for r in csv.DictReader(f)}
    fields = defaultdict(list)
    phrases = defaultdict(list)
    for file, group in [("fiction", fields), ("phrases", phrases)]:
        for src, a, b, *_, raw in json.loads(
            (out / "parsed" / (file + ".json")).read_text()
        ):
            key = f"r{int(src[1:]):02d}"
            assert reports[key]["text"][a:b] == raw
            group[key].append(raw)
    with (out / "incident.csv").open() as f:
        verbs = {r["id"]: int(r["predicates"]) for r in csv.DictReader(f)}
    rows = []
    for k, r in reports.items():
        text = r["text"]
        observed = fields[k]
        times = re.findall(r"\b\d{1,2}:\d{2}(?: PM)?", text)
        relay = [v for v in observed if v in reports]
        rows.append(
            {
                "id": k,
                "predicates": verbs[k],
                "phrases": len(phrases[k]),
                "literal": len(observed),
                "clock_strings": len(times),
                "clock_found": sum(x in observed for x in times),
                "report_ids": len(relay),
            }
        )
    save(out / "raw-fiction.csv", rows)


def audit(s, notes, out, cursor=None):
    if cursor:
        pages = tables(cursor, "pages.jsonl")
    selected = tables(out, "answers.jsonl")
    counts = defaultdict(Counter)
    parents = defaultdict(Counter)
    diffs = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    detail = []
    flow = Counter()
    data = {
        r["scope"]: r
        for r in map(json.loads, (out / "fields.jsonl").read_text().splitlines())
    }
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        graph = data.pop(k)
        values = graph["values"]
        by_source = defaultdict(set)
        for src, _, _, u, v, *_ in values:
            by_source[src].add((u, v))
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        tasks = [
            (q, alt)
            for c, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[c], strict=True)
        ]
        raw = json.loads((out / "input" / (k + ".json")).read_text())
        if cursor:
            batch = pages.pop(k)
        for pos, ((q, alt), ans, query) in enumerate(
            zip(tasks, selected.pop(k), raw["questions"], strict=True), 1
        ):
            assert q["question"] == alt["question"] == query["text"] and q.get(
                "source_chat_ids"
            ) == alt.get("source_chat_ids")
            rowids = {x[0] for x in ans["windows"]}
            alerts = ans["dispute_links"]
            outside = sum(
                any(not set(graph["disputes"][j][:2]) <= rowids for j in js)
                for js in alerts.values()
            )
            flow.update(
                questions=1,
                reports=len(rowids),
                alert_reports=len(alerts),
                outside=outside,
                projected=len(ans["rows"]),
                challenged=sum(bool(x["challenges"]) for x in ans["rows"]),
                qualified=sum(x["qualified"] for x in ans["rows"]),
                partial_year=sum(x["partial_year"] for x in ans["rows"]),
                without_action=sum(not x["actions"] for x in ans["rows"]),
            )
            flow[ans["review"]] += 1
            status, refs = sources(q.get("source_chat_ids"), index)
            flow["source_" + status] += 1
            if status != "valid":
                continue
            possible = set().union(*(by_source[x] for x in refs)) - tokens(
                [q["question"]]
            )
            arms = {
                name: ans[name]
                for name in ["reports", "visible", "local", "typed", "tied"]
            }
            arms["first"] = ans["visible"][:3]
            arms["one"] = ans["typed"][:1]
            if cursor:
                ordered = [
                    row["index"] for page in batch[pos - 1]["pages"] for row in page
                ]
                assert sorted(ordered) == sorted(ans["visible"])
                order = batch[pos - 1]["report_order"]
                assert set(order) == rowids and all(
                    int(i[1:]) < int(j[1:]) for i, j in itertools.pairwise(order)
                )
                for mode, sources_seen in [
                    ("parents", rowids),
                    ("visible_only", {values[i][0] for i in ordered}),
                    ("first_page", {values[i][0] for i in ordered[:3]}),
                ]:
                    parents[mode].update(
                        questions=1,
                        complete=int(refs <= sources_seen),
                        some=int(bool(refs & sources_seen)),
                        cited=len(refs),
                        present=len(refs & sources_seen),
                        offered=len(sources_seen),
                    )
                for size in (3, 6, 12):
                    arms[f"take{size}"] = ordered[:size]
            for version, ref in [("original", q), ("corrected", alt)]:
                target = tokens(ref["rubric"]) & possible
                if not target:
                    continue
                d = {
                    "scope": k,
                    "position": pos,
                    "version": version,
                    "targets": len(target),
                    "review": ans["review"],
                    "ties": len(ans["tied"]),
                }
                for name, ids in arms.items():
                    pairs = [(values[i][0], tuple(values[i][3:5])) for i in ids]
                    hits = {pair for src, pair in pairs if src in refs} & target
                    complete = int(hits == target)
                    counts[version, name].update(
                        eligible=1,
                        complete=complete,
                        targets=len(target),
                        found=len(hits),
                        offered=len(ids),
                        distinct_other=len({pair for _, pair in pairs} - target),
                        unsupported=sum(
                            src not in refs or pair not in target for src, pair in pairs
                        ),
                        clean=int(
                            complete
                            and all(
                                src in refs and pair in target for src, pair in pairs
                            )
                        ),
                    )
                    d[name] = len(hits)
                for control in ("first", "local"):
                    delta = int(d["typed"] == len(target)) - int(
                        d[control] == len(target)
                    )
                    item = diffs[version, control][k]
                    item[0] += delta
                    item[1] += 1
                    d["vs_" + control] = delta
                assert d["typed"] <= d["visible"] <= d["reports"] <= len(target)
                detail.append(d)
    assert not selected and not data and flow["questions"] == 2000
    if cursor:
        assert not pages
        save(
            cursor / "coverage.csv",
            [
                dict(version=v, arm=a, **c)
                for (v, a), c in counts.items()
                if a.startswith("take") or a == "visible"
            ],
        )
        save(cursor / "addresses.csv", [dict(mode=m, **c) for m, c in parents.items()])
        save(cursor / "breakdown.csv", detail)
        for version in ("original", "corrected"):
            sample = defaultdict(lambda: [0, 0])
            for d in detail:
                if d["version"] == version:
                    sample[d["scope"]][0] += int(d["take3"] == d["targets"]) - int(
                        d["first"] == d["targets"]
                    )
                    sample[d["scope"]][1] += 1
            print(version, "take3 minus first interval", interval(sample))
        return
    save(out / "flow.csv", [dict(sorted(flow.items()))])
    save(out / "detail.csv", detail)
    save(
        out / "score.csv", [dict(version=v, arm=a, **c) for (v, a), c in counts.items()]
    )
    contrasts = []
    for (v, control), sample in diffs.items():
        lo, hi = interval(sample)
        cases = [r["vs_" + control] for r in detail if r["version"] == v]
        contrasts.append(
            {
                "version": v,
                "control": control,
                "scopes": len(sample),
                "n": len(cases),
                "wins": cases.count(1),
                "losses": cases.count(-1),
                "difference_pp": round(100 * sum(cases) / len(cases), 3),
                "lo": lo,
                "hi": hi,
            }
        )
    save(out / "paired.csv", contrasts)
    print(sha(out / "answers.jsonl"), flow["questions"])
    fiction(notes, out)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
