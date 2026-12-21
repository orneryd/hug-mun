"""Retokenize the cited original text and independently apply the byte cutoff."""

import ast
import json
import sys
from collections import Counter, defaultdict
from itertools import chain
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from measure import save
from measure_fields import literals
from measured_spans import tokenize


def length(k, t):
    line = json.dumps(
        [k, t["role"], t["time_anchor"], t["content"]],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return len(line.encode("utf-8")) + 1


def audit(s, out, dest):
    scores = defaultdict(Counter)
    tasks = {scope: (turns, labels) for scope, turns, labels in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as stream:
        for graph in map(json.loads, stream):
            scope = graph["scope"]
            ts, labels = tasks.pop(scope)
            by_id = defaultdict(list)
            by_key = {}
            for i, t in enumerate(ts, 1):
                k = t["role"][0] + str(i)
                by_id[t["id"]].append(k)
                by_key[k] = t
            prices = {k: length(k, t) for k, t in by_key.items()}
            total = sum(prices.values())
            saved = defaultdict(set)
            for x in graph["values"]:
                assert by_key[x[0]]["content"][x[1] : x[2]] == x[10]
                saved[x[0]].add(tuple(x[3:5]))
            first = json.loads((out / "results" / (scope + ".json")).read_text())
            more = json.loads((out / "horizon" / (scope + ".json")).read_text())
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            pairs = [
                (q, a)
                for category, qs in ast.literal_eval(labels).items()
                for q, a in zip(qs, corrected[category], strict=True)
            ]
            for (q, a), base, pages in zip(pairs, first, more, strict=True):
                status, refs = sources(q.get("source_chat_ids"), by_id)
                if status != "valid":
                    continue
                possible = set.union(*(saved[k] for k in refs)) - literals(
                    [q["question"]]
                )
                if not possible:
                    continue
                complete = base["128000"]["full"]["opened"]
                seen = set()
                used = 0
                for k in chain(complete, *pages["128000"]["wide"]):
                    if (used + prices[k]) * 10 > total:
                        break
                    assert k not in seen
                    seen.add(k)
                    used += prices[k]
                for name, item in (("original", q), ("corrected", a)):
                    targets = possible & literals(item["rubric"])
                    if not targets:
                        continue
                    evidence = set()
                    raw_values = set()
                    for k in refs & seen:
                        evidence.update(saved[k])
                        raw_values.update(
                            (u, v) for _, _, u, v, _ in tokenize(by_key[k]["content"])
                        )
                    scores[name].update(
                        n=1,
                        targets=len(targets),
                        seen=len(targets & evidence),
                        retokenized=len(targets & raw_values),
                        all_retokenized=int(targets <= raw_values),
                        all_citations=int(refs <= seen),
                        bytes=used,
                        opened=len(seen),
                    )
    assert not tasks and len(scores) == 2
    assert all(r["n"] == 379 and r["targets"] == 503 for r in scores.values()), scores
    save(dest, [dict(version=k, **v) for k, v in scores.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
