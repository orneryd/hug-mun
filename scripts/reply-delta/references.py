"""Audit ambiguous and absent reference targets without resolving them from answers."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save


def inspect(s, out):
    groups = defaultdict(Counter)
    for _, ts, meta in chats(s, True):
        index, docs = addresses(ts)
        for cat, qs in ast.literal_eval(meta).items():
            for q in qs:
                raw = q.get("source_chat_ids")
                status, _ = sources(raw, index)
                if status not in ("missing", "ambiguous"):
                    continue
                keys = set(flatten(raw))
                missing = {k for k in keys if not index.get(k)}
                dup = [index[k] for k in keys if len(index.get(k, ())) > 1]
                different = sum(len({docs[k]["content"] for k in ks}) > 1 for ks in dup)
                cross = sum(len({docs[k]["role"] for k in ks}) > 1 for ks in dup)
                times = sum(len({docs[k]["time_anchor"] for k in ks}) > 1 for ks in dup)
                for g in ("all", cat):
                    groups[g, status].update(
                        n=1,
                        identifiers=len(keys),
                        missing=len(missing),
                        nonunique=len(dup),
                        distinct_text=different,
                        different_speaker=cross,
                        different_anchor=times,
                        any_distinct_text=int(different > 0),
                    )
    save(
        out / "references.csv",
        [dict(group=g, status=t, **r) for (g, t), r in groups.items()],
    )


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
