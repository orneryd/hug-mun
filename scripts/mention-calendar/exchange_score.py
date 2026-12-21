"""Score the published sweep, including questions without source coverage separately."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from reply_score import tables


def evaluate(s, out, path="extrapolate.jsonl", table="exchanges.csv"):
    before = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    added = tables(out, path)
    summary = defaultdict(Counter)
    for k, turns, labels in chats(s, True):
        byid = defaultdict(list)
        for i, t in enumerate(turns, 1):
            byid[t["id"]].append(t["role"][0] + str(i))
        tasks = [(cat, q) for cat, qs in ast.literal_eval(labels).items() for q in qs]
        for (cat, q), old, new in zip(tasks, before.pop(k), added.pop(k), strict=True):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, byid)
            target = (
                {byid[x][0] for x in flatten(raw)}
                if status in ("valid", "nonuser")
                else set()
            )
            initial = set(old["back"])
            full = len(initial) == len(turns)
            assert len(set(map(len, new.values()))) == 1
            for pairs in [24, 96, 256]:

                def complete(ids, n=pairs, base=initial, refs=target):
                    return bool(refs) and refs <= base.union(ids[: 2 * n])

                dense = complete(new["dense"])
                for arm, ids in new.items():
                    chosen = initial.union(ids[: pairs * 2])
                    assert (
                        len(chosen) == len(initial) + min(2 * pairs, len(ids))
                        and len(chosen) - len(initial)
                        <= (len(turns) - len(initial)) // 2
                    )
                    hit = complete(ids)
                    for group in ("all", cat):
                        c = summary[group, pairs, arm]
                        c.update(
                            n=1,
                            eligible=int(bool(target)),
                            targets=len(target),
                            read=len(chosen),
                            found=len(chosen & target),
                            remaining=len(target - chosen),
                            complete=int(hit),
                            won=int(hit and not dense),
                            lost=int(dense and not hit),
                            prior_full=int(full),
                            eligible_partial=int(bool(target) and not full),
                            complete_partial=int(hit and not full),
                            changed=int(hit and not target <= initial),
                        )
    assert not before and not added
    save(
        out / table,
        [
            dict(group=g, limit=n, arm=a, **r)
            for (g, n, a), r in sorted(summary.items())
        ],
    )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
