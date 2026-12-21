"""Post-score locality audit, never consumed during retrieval."""

import ast
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from reply_score import tables


def run(s, out):
    prior = s / "claim-anchors-v1/verified"
    base = tables(prior, "exchanges.jsonl")
    expansion = tables(out, "extrapolate.jsonl")
    stats = defaultdict(Counter)
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        addresses = {}
        user = -1
        session = 0
        for j, t in enumerate(turns, 1):
            key = t["role"][0] + str(j)
            index[t["id"]].append(key)
            if t["role"] == "user":
                user += 1
                session += int(bool(t.get("time_anchor")))
            addresses[key] = (user, session)
        questions = [
            (cat, q) for cat, qs in ast.literal_eval(labels).items() for q in qs
        ]
        for (cat, q), prior_row, more in zip(
            questions, base.pop(k), expansion.pop(k), strict=True
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, index)[0] not in ("valid", "nonuser"):
                continue
            target = {index[t][0] for t in flatten(raw)}
            for step, selected in [
                ("start", set(prior_row["back"])),
                ("nearby", set(prior_row["back"]) | set(more["nearby"])),
            ]:
                loc = defaultdict(list)
                for key in selected:
                    if key[0] == "u":
                        pos, group = addresses[key]
                        loc[group].append(pos)
                for positions in loc.values():
                    positions.sort()
                if target <= selected:
                    continue
                adjacent = {
                    (i + delta, g)
                    for g, xs in loc.items()
                    for i in xs
                    for delta in (-3, -2, -1, 1, 2, 3)
                }
                near = Counter()
                unread = Counter()
                for key, coord in addresses.items():
                    if key in selected:
                        continue
                    unread[key[0]] += 1
                    near[key[0]] += int(
                        coord in adjacent and coord[0] not in loc.get(coord[1], ())
                    )
                for idx in sorted(target - selected):
                    pos, group = addresses[idx]
                    seen = loc[group]
                    split = bisect_left(seen, pos)
                    l = pos - seen[split - 1] if split else float("inf")
                    r = seen[split] - pos if split < len(seen) else float("inf")
                    dist = min(l, r)
                    for label in ("all", cat, k.split("-")[0]):
                        stats[label, step].update(
                            missing=1,
                            expected_within_three=near[idx[0]] / unread[idx[0]],
                            user=int(idx[0] == "u"),
                            reply=int(idx[0] == "a"),
                            unseen_session=int(not seen),
                            same_position=int(dist == 0),
                            within_three=int(0 < dist <= 3),
                            short_gap=int(0 < l <= 3 and 0 < r <= 3),
                            within_ten=int(3 < dist <= 10),
                            distant=int(bool(seen) and dist > 10),
                        )
    assert stats["all", "nearby"]["missing"] == 1225
    save(
        out / "missing.csv",
        [dict(group=k, stage=t, **v) for (k, t), v in sorted(stats.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
