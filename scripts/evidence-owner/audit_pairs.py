"""Exploratory, after grading. Do not expose the audit or any labels to selection."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from owner_rank import extract, merit, question, side
from read_review import snapshot


def run(s, x, out):
    rows = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, _, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        qs = json.loads((x / "queries" / (scope + ".json")).read_text())["reads"]
        with np.load(out / "depth" / (scope + ".npz")) as f:
            data = {
                k: f[k]
                for k in (
                    "conditional",
                    "owner",
                    "ownerheld",
                    "compact_pair",
                    "compact_pairheld",
                    "tight",
                    "neutral_pair",
                    "neutral_pairrank",
                    "ownerrank",
                )
            }
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            ctl = data["conditional"][i]
            request = question(qs[i]["text"])

            before = all(ctl[pos[k]] <= 5 for k in want)
            for k in sorted(want):
                j = pos[k]
                if ctl[j] <= 5 and data["owner"][i, j] > 5:
                    left, right = (
                        side(request, extract(docs[t]["content"], request.words))
                        for t in (parents[k], k)
                    )
                    cost = {
                        a: sum(fees[t] for t in parents if data[a + "held"][i, pos[t]])
                        for a in ("owner", "compact_pair")
                    }
                    assert not merit(request.role, left, right, "owner")
                    reason = (
                        "no_overlap"
                        if not right.peak
                        else "no_eligible_piece"
                        if not right.answer
                        else "support_threshold"
                    )
                    for group in (
                        "all_displaced",
                        "complete_before" if before else "partial_before",
                    ):
                        rows[group].update(
                            n=1,
                            compact_kept=int(data["compact_pair"][i, j] <= 5),
                            larger_than_compact=int(cost["owner"] > 2000),
                            compact_no_trade=int(cost["compact_pair"] == 0),
                            parent_cited=int(parents[k] in want),
                        )
                        rows[group][reason] += 1
                if data["neutral_pairrank"][i, j] > 0 and data["ownerrank"][i, j] == 0:
                    rows["filtered_citations"].update(
                        n=1,
                        user_hint=int(request.role == "user"),
                        neutral_retrieved=int(data["neutral_pair"][i, j] <= 5),
                    )
                if (
                    data["neutral_pair"][i, j] <= 5
                    and ctl[j] > 5
                    and all(data["neutral_pair"][i, pos[t]] <= 5 for t in want)
                ):
                    rows["neutral_winning_additions"].update(
                        n=1,
                        user_hint=int(request.role == "user"),
                        prior_tight_won=int(
                            all(data["tight"][i, pos[t]] <= 5 for t in want)
                        ),
                        parent_cited=int(parents[k] in want),
                    )
    cols = sorted(set().union(*(c for c in rows.values())))
    save(
        out / "audit.csv",
        [
            dict(group=g, **{c: v.get(c, "") for c in cols})
            for g, v in sorted(rows.items())
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
