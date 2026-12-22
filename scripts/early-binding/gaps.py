"""Exploratory diagnostic only. Uses labels after sealing. No feedback to retrieval."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from contribution import request
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from read_review import snapshot
from scope_binding import extract
from second_read import load


def run(s, prior, src, out):
    rows = iter(load(out / "trace.json"))
    questions = load(prior / "questions.json")
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, spans, groups, fees = snapshot(s, scope, ts)
        frames = {**spans, **load(src / "frames" / (scope + ".json"))}
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as d:
            tight = d["tight"]
            eligible = d["eligiblemask"]
        for i, (kind, q) in enumerate(
            (kind, q) for kind, qs in ast.literal_eval(meta).items() for q in qs
        ):
            record = next(rows)
            assert (record["scope"], record["i"]) == (scope, i)
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            gap = {k for k in want if tight[i, pos[k]] > 5}
            if not gap:
                continue
            text, parsed = questions[scope][i]
            query = extract(text, parsed)
            verbs = {r.verb for r in query}
            terms = request(text)[0]
            for k in gap:
                parent = parents.get(k)
                allowed = not parent or (
                    tight[i, pos[parent]] <= 4 and eligible[i, pos[k]]
                )
                need = {k} | set(groups.get(parent or k, ()))
                cheap = sum(fees[j] for j in need if tight[i, pos[j]] > 4) <= 2000
                local = {
                    r[4].casefold() for r in frames.get(k, ()) if r[3] - r[2] <= 240
                }
                overlap = terms & request(docs[k]["content"])[0]
                offered = k in record["hits"]
                chosen = bool(record["choices"]) and k == record["choices"]["early"][0]
                same = bool(verbs & local)
                assert not offered or (same and allowed)
                for size in ["all", "single"] if len(gap) == 1 else ["all"]:
                    for role in ("both", "reply" if parent else "user"):
                        totals[size, role].update(
                            missing=1,
                            reachable=int(allowed),
                            affordable=int(allowed and cheap),
                            no_question_action=int(not verbs),
                            no_source_action=int(not local),
                            same_verb=int(same),
                            term_overlap=int(bool(overlap)),
                            two_terms=int(len(overlap) >= 2),
                            affordable_same_verb=int(allowed and cheap and same),
                            affordable_terms=int(allowed and cheap and bool(overlap)),
                            affordable_two_terms=int(
                                allowed and cheap and len(overlap) >= 2
                            ),
                            parent_is_visible_citation=int(parent in want - gap),
                            offered=int(offered),
                            affordable_offered=int(offered and cheap),
                            selected=int(chosen),
                        )
    assert next(rows, None) is None and totals["all", "both"]["missing"] == 2249
    save(
        out / "gaps.csv",
        [dict(size=s, source=r, **v) for (s, r), v in sorted(totals.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
