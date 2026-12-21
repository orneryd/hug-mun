"""Post-score diagnostic. Identify questions that fail despite broad retrieval."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from reply_score import tables


def audit(s, out):
    old = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    new = tables(out, "ranked.jsonl")
    counts = defaultdict(Counter)
    fractions = defaultdict(list)
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        questions = [
            (k, q.get("source_chat_ids"))
            for k, qs in ast.literal_eval(labels).items()
            for q in qs
        ]
        for (cat, raw), base, rank in zip(
            questions, old.pop(scope), new.pop(scope), strict=True
        ):
            status, _ = sources(raw, index)
            if status not in ("valid", "nonuser"):
                continue
            needed = {index[k][0] for k in flatten(raw)}
            for name, read in [
                ("original", set(base["back"] + rank["wide"]["original"])),
                ("both", set(base["back"] + rank["wide"]["both"])),
                (
                    "extended",
                    set(
                        base["back"]
                        + rank["wide"]["original"]
                        + rank["follow"]["smooth"]
                    ),
                ),
            ]:
                missing = needed - read
                for key in ("all", scope.split("-")[0], cat):
                    total = counts[key, name]
                    total.update(
                        eligible=1,
                        candidate=len(read),
                        available=len(turns),
                        targets=len(needed),
                        missing=len(missing),
                        incomplete=int(bool(missing)),
                        one_missing=int(len(missing) == 1),
                        ten_or_more=int(len(missing) >= 10),
                        none_seen=int(len(missing) == len(needed)),
                        full_read=int(len(read) == len(turns)),
                    )
                    fractions[key, name].append(len(read) / len(turns))
    assert not new and not old
    rows = []
    for k, v in sorted(counts.items()):
        rows.append(
            dict(
                group=k[0],
                arm=k[1],
                **v,
                median_fraction=round(float(np.median(fractions[k])), 5),
            )
        )
    save(out / "remaining.csv", rows)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
