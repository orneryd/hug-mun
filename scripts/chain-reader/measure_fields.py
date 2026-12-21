"""Compare sealed field pages to both rubrics after retrieval."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from measure import save
from measured_spans import tokenize

from field_view import graph_views


def literals(lines):
    return {(u, v) for text in lines for _, _, u, v, _ in tokenize(text)}


def audit(s, out):
    stats = defaultdict(Counter)
    tasks = {k: (turns, labels) for k, turns, labels in chats(s, True)}
    for reader in graph_views(s, out):
        k = reader.scope
        turns, labels = tasks.pop(k)
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        items = [
            (q, alt)
            for cat, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        for j, (q, alt) in enumerate(items):
            status, refs = sources(q.get("source_chat_ids"), index)
            if status != "valid":
                continue
            possible = {
                (o["unit"], o["value"]) for x in refs for o in reader.postings[x]
            } - literals([q["question"]])
            for ver, meta in (("original", q), ("corrected", alt)):
                target = possible & literals(meta["rubric"])
                if not target:
                    continue
                for arm in ("direct", "walk", "step"):
                    found = set()
                    total = 0
                    offset = 0
                    for cap in (24, 48, 96):
                        while offset < cap:
                            page = reader.fetch(
                                j, offset, count=min(24, cap - offset), arm=arm
                            )
                            assert page["decision"] is None
                            for row in page["rows"]:
                                total += len(row["observations"])
                                if row["user"] in refs:
                                    found.update(
                                        (x["unit"], x["value"])
                                        for x in row["observations"]
                                    )
                            if page["next_offset"] is None:
                                offset = cap
                                break
                            offset = page["next_offset"]
                        stats[ver, arm, cap].update(
                            questions=1,
                            targets=len(target),
                            matched=len(target & found),
                            complete=int(target <= found),
                            offered=total,
                        )
    assert not tasks
    save(
        out / "fields.csv",
        [dict(version=v, arm=a, cap=c, **x) for (v, a, c), x in stats.items()],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
