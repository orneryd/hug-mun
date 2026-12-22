"""Post-selection failure accounting. Never export source IDs or questions."""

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


def audit(s, b, native, out):
    plans = json.loads((native / "plans.json").read_text())
    table = defaultdict(Counter)
    for name, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        loc = {k: i for i, k in enumerate(docs)}
        gates = json.loads((out / "events" / (name + ".json")).read_text())
        streams = {
            g["form"]: set(g["ids"])
            for g in json.loads((native / "streams" / (name + ".json")).read_text())
            if g["role"] == "action"
        }
        with np.load(b / "trial/order" / (name + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            dynamic = z["dynamic"]
        questions = ((cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs)
        for (cat, q), gate, plan, at in zip(
            questions, gates, plans[name], dynamic, strict=True
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            need = {ix[k][0] for k in flatten(raw)}
            miss = {k for k in need if not at[loc[k]]}
            seen = set().union(*(streams.get(a, set()) for a, _, _ in plan))
            when = gate["stop"]["cursor"]
            lost = {k for k in need if at[loc[k]] > when} if when else set()
            for group, value in (
                ("action_count", "multiple" if len(plan) > 1 else str(len(plan))),
                ("ability", cat),
            ):
                table[group, value].update(
                    n=1,
                    incomplete=int(bool(miss)),
                    missing=len(miss),
                    missing_in_any_verb=len(miss & seen),
                    missing_reply=sum(k.startswith("a") for k in miss),
                    triggered=int(when > 0),
                    missed_after_cursor=len(lost),
                    after_in_verb=len(lost & seen),
                )
    save(
        out / "scope_audit.csv",
        [dict(group=k, value=v, **d) for (k, v), d in sorted(table.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
