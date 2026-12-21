"""Grade-only inventory. Never select a particular duplicate source address."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save


def addresses(ts):
    index = defaultdict(list)
    directory = {}
    for j, t in enumerate(ts, 1):
        address = t["role"][0] + str(j)
        index[t["id"]].append(address)
        directory[address] = t
    return index, directory


def run(s, out):
    status = defaultdict(Counter)
    repeated = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        index, table = addresses(ts)
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        for cat, questions in ast.literal_eval(meta).items():
            for q, alt in zip(questions, corrected[cat], strict=True):
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                state, _ = sources(ids, index)
                keys = set(flatten(ids)) if ids is not None else set()
                dup = [index[x] for x in keys if len(index[x]) > 1]
                status[cat].update(
                    {state: 1},
                    n=1,
                    changed=int(q["rubric"] != alt["rubric"]),
                    partial=int(state == "empty" and bool(keys)),
                )
                if not dup:
                    continue
                variants = [len({table[x]["content"] for x in group}) for group in dup]
                roles = [len({table[x]["role"] for x in group}) for group in dup]
                repeated[state].update(
                    requests=1,
                    ids=len(dup),
                    same_text=sum(n == 1 for n in variants),
                    mixed_roles=sum(n > 1 for n in roles),
                    different_text=sum(n > 1 for n in variants),
                    all_same=int(max(variants) == max(roles) == 1),
                    max_pair_or_more=int(max(map(len, dup)) > 2),
                )
    columns = (
        "n",
        "valid",
        "nonuser",
        "absent",
        "empty",
        "partial",
        "missing",
        "ambiguous",
        "changed",
    )
    save(
        out / "inventory.csv",
        [dict(category=k, **{c: v[c] for c in columns}) for k, v in status.items()],
    )
    save(out / "repeated.csv", [dict(state=k, **v) for k, v in repeated.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
