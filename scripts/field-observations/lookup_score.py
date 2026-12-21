"""Cited report addresses across both label versions. No rubric-value credit."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assess import interval
from dialogue_pack import chats
from dual_pack import sources
from measure import save
from reply_score import tables


def audit(s, cursor):
    requests = tables(cursor, "requests.jsonl")
    scores = defaultdict(Counter)
    contrasts = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    groups = defaultdict(Counter)
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        tasks = [
            (q, alt)
            for c, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[c], strict=True)
        ]
        for (q, alt), arms in zip(tasks, requests.pop(k), strict=True):
            assert (
                q.get("source_chat_ids") == alt.get("source_chat_ids")
                and q["question"] == alt["question"]
            )
            status, refs = sources(q.get("source_chat_ids"), index)
            if status != "valid":
                continue
            base = set(arms["continue"])
            initial = set(arms["continue"][:24])
            g = (
                "1"
                if len(refs) == 1
                else "2-24"
                if len(refs) <= 24
                else "25-48"
                if len(refs) <= 48
                else "49+"
            )
            groups[g].update(
                questions=1,
                cited=len(refs),
                initial=int(refs <= initial),
                complete=int(refs <= base),
                none=int(not (initial & refs)),
            )
            for arm, ids in arms.items():
                pool = set(ids)
                delta = int(refs <= pool) - int(refs <= base)
                sample = contrasts[arm][k]
                sample[0] += delta
                sample[1] += 1
                scores[arm].update(
                    n=1,
                    complete=int(refs <= pool),
                    some=int(bool(refs & pool)),
                    cited=len(refs),
                    found=len(refs & pool),
                    changed=int(pool != base),
                    wins=int(delta > 0),
                    losses=int(delta < 0),
                )
    assert not requests
    rows = []
    for arm, c in scores.items():
        lo, hi = interval(contrasts[arm])
        rows.append(dict(arm=arm, **c, lo_pp=lo, hi_pp=hi))
    save(cursor / "lookup.csv", rows)
    save(
        cursor / "capacity.csv", [dict(required=g, **groups[g]) for g in sorted(groups)]
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
