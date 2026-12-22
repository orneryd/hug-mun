"""Exploratory post-seal accounting. Never rerank from these results."""

import ast
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot


def run(s, out):
    counts = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        with np.load(out / "depth" / (scope + ".npz")) as data:
            d = {
                k: data[k]
                for k in (
                    "ids",
                    "conditional",
                    "conditionalcost",
                    "eligiblemask",
                    "neutral_pair",
                    "fused",
                    "fusedrank",
                    "fusedheld",
                    "same_ref",
                    "any_ref",
                    "whole",
                    "exchange_raw",
                    "whole_list",
                    "passage",
                )
            }
        assert list(docs) == d["ids"].tolist()
        assert np.array_equal(d["whole"], d["exchange_raw"])
        pos = {k: j for j, k in enumerate(docs)}
        cost = np.array([fees[k] for k in docs])
        for i, q in enumerate(q for qs in ast.literal_eval(meta).values() for q in qs):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            need = {ix[j][0] for j in flatten(raw)}
            if not need:
                continue
            idx = [pos[k] for k in need]
            primary = d["fused"][i, idx] <= 5
            same = d["same_ref"][i, idx] <= 5
            any_ref = d["any_ref"][i, idx] <= 5
            counts.update(
                scored=1,
                matched_gain=int((same & ~primary).sum()),
                matched_loss=int((primary & ~same).sum()),
                matched_only=int((same & ~any_ref).sum()),
                any_only=int((any_ref & ~same).sum()),
                matched_wins=int(same.all() and not primary.all()),
                matched_losses=int(primary.all() and not same.all()),
            )
            ctl = d["conditional"][i]
            gap = [k for k in need if ctl[pos[k]] > 5]
            spare = LIMIT - int(d["conditionalcost"][i, 4])
            room = spare + sum(
                fees[k]
                for k in parents
                if ctl[pos[k]] == 5 and k not in need and parents[k] not in groups
            )
            if (
                not gap
                or not all(d["eligiblemask"][i, pos[k]] for k in gap)
                or sum(fees[k] for k in gap) > min(room, 8000)
            ):
                continue
            rank = d["fusedrank"][i]
            for k in gap:
                r = rank[pos[k]]
                if not 0 < r <= 4 or d["fusedheld"][i, pos[k]]:
                    continue
                prior = int(cost[(rank < r) & d["fusedheld"][i]].sum())
                counts.update(
                    missed=1,
                    over_incoming_cap=int(prior + fees[k] > 8000),
                    space_or_value=int(prior + fees[k] <= 8000),
                    no_prior_purchase=int(not prior),
                    larger_than_spare=int(fees[k] > spare),
                    would_have_fit_before_purchases=int(fees[k] <= spare),
                )
    assert counts["scored"] == 1733
    save(out / "postcheck.csv", [dict(counts)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
