"""Post hoc ceilings for the six policies. No selector may read these labels."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from page import Reader
from reallocate import RATES

from select_links import EXTRA


def classify(needed, delivered, parents):
    first = delivered["wide"]
    missed = needed - first
    union = set.union(*delivered.values())
    unseen = needed - union
    replies = unseen & parents
    result = {
        "n": 1,
        "baseline": int(not missed),
        "oracle": int(any(needed <= v for v in delivered.values())),
        "union": int(not unseen),
        "still_missing": len(unseen),
        "missing_replies": len(replies),
        "unseen_user_sets": int(bool(unseen - parents)),
        "unseen_reply_only_sets": int(bool(unseen) and unseen <= parents),
        "unseen_both_sets": int(bool(unseen - parents) and bool(replies)),
    }
    assert result["baseline"] <= result["oracle"] <= result["union"]
    return result


def audit(s, out, prior, main, dest):
    stats = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        name = scope + ".json"
        reader = Reader(s / "chain-reader-v1/final/chains", scope)
        parents = set(filter(None, reader.replies))
        idx, docs = addresses(ts)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        trial = json.loads((out / "pages" / name).read_text())
        base = json.loads((main / "pages" / name).read_text())
        first = json.loads((prior / "results" / name).read_text())
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for (cat, q), plan, orig, start in zip(tasks, trial, base, first, strict=True):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, idx)
            if status not in ("valid", "nonuser"):
                continue
            need = {idx[x][0] for x in flatten(raw)}
            assert set(plan) == set(EXTRA)
            order = start["128000"]["full"]["opened"] + [
                k for batch in orig["wide"] for k in batch
            ]
            for rate in RATES:
                # Parent messages are fixed by construction. Reconstruct them
                # from the full baseline order at this cut, independently.
                users = set()
                remaining = sum(fees.values()) * rate // 100
                all_seen = set()
                for k in order:
                    if fees[k] > remaining:
                        break
                    remaining -= fees[k]
                    all_seen.add(k)
                    if k not in parents:
                        users.add(k)
                choices = {
                    key: users | {k for page in by_rate[str(rate)] for k in page}
                    for key, by_rate in plan.items()
                }
                assert choices["wide"] == all_seen
                c = classify(need, choices, parents)
                c["extra_bytes"] = sum(
                    fees[k] for k in set.union(*choices.values()) - choices["wide"]
                )
                for group in ("all", cat):
                    stats[rate, group].update(c)
    assert all(stats[rate, "all"]["n"] == 1733 for rate in RATES)
    save(dest, [dict(percent=p, group=g, **r) for (p, g), r in stats.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
