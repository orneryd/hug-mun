"""Exploratory, label-aware diagnostic. Run only after the primary study is sealed."""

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
from preference import LIMIT
from read_review import snapshot
from target import LIGHT, actions, bind


def run(s, out):
    from pair_probe import collect

    batch = []
    qs = json.loads((out / "questions.json").read_text())
    counts = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, spans, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        keys = list(docs)
        with np.load(out / "depth" / (scope + ".npz")) as f:
            d = dict(f)
        for i, (category, q) in enumerate(
            (cat, q) for cat, group in ast.literal_eval(meta).items() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            ctl = d["conditional"][i]
            gap = {k for k in want if ctl[pos[k]] > 5}
            room = (
                LIMIT
                - int(d["conditionalcost"][i, -1])
                + sum(
                    fees[k]
                    for k in parents
                    if ctl[pos[k]] == 5 and k not in want and parents[k] not in groups
                )
            )
            feasible = (
                gap
                and all(d["eligiblemask"][i, pos[k]] for k in gap)
                and sum(fees[k] for k in gap) <= min(room, 8000)
            )
            if feasible:
                collect(
                    batch,
                    *qs[scope][i],
                    gap,
                    want,
                    d["eligiblemask"][i],
                    docs,
                    parents,
                    fees,
                    pos,
                )
            p, t, _fresh = map(int, d["nominations"][i])
            for g in ("total", category):
                c = counts[g]
                if t >= 0:
                    c.update(
                        proposed=1,
                        user_only=int(not want.intersection(parents)),
                        already_complete=int(not gap),
                        parent_cited=int(parents[keys[t]] in want),
                        any_missing_link=int(
                            any(d["eligiblemask"][i, pos[k]] for k in gap)
                        ),
                        missing_reply=int(bool(gap.intersection(parents))),
                    )
                if p >= 0:
                    c.update(
                        selected=1,
                        selected_parent_cited=int(parents[keys[p]] in want),
                        selected_reply_cited=int(keys[p] in want),
                    )
                if not feasible:
                    continue
                c.update(
                    affordable=1,
                    one_missing=int(len(gap) == 1),
                    selected_in_gap_questions=int(p >= 0),
                    nominated_in_gap_questions=int(t >= 0),
                )
                text, rows = qs[scope][i]
                verbs = {
                    a.verb for a in actions(None, text, rows) if a.verb not in LIGHT
                }
                for k in gap:
                    pk = parents[k]
                    index = defaultdict(list)
                    for a in actions(pk, docs[pk]["content"], spans[pk]):
                        index[a.verb].append(a)
                    _, family, status = bind(text, rows, index, {pk})
                    c.update(
                        needed=1,
                        cited_parent=int(pk in want),
                        has_action=int(bool(index)),
                        question_has_action=int(bool(verbs)),
                        same_verb=int(bool(verbs.intersection(index))),
                        same_family=int(bool(family)),
                        locally_unique=int(status == "bound"),
                    )
    assert counts["total"]["affordable"] == 43 and counts["total"]["needed"] == 59
    (out / "probe_input.json").write_text(json.dumps(batch))
    fields = sorted(counts["total"])
    save(
        out / "funnel.csv",
        [
            dict(category=k, **{f: v[f] for f in fields})
            for k, v in sorted(counts.items())
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
