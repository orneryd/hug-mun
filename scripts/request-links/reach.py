"""Post-selection diagnostic on missing replies. Never called by a selector."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from page import Reader
from read_slot import words
from reallocate import RATES


def evidence(query, docs, parent, reply, requests, links):
    clauses = links[reply]
    direct = any(query.intersection(c[5]) for c in clauses if not c[-1])
    extended = direct or any(query.intersection(c[5]) for c in clauses)
    expanded = extended or any(
        query & words(docs[reply]["content"][l:h]) for _, _, _, l, h, _, _ in clauses
    )
    return {
        "missing_replies": 1,
        "parent_recognized": int(parent in requests),
        "linked": int(bool(clauses)),
        "direct": int(direct),
        "extended": int(extended),
        "expanded": int(expanded),
        "anywhere": int(bool(query & words(docs[reply]["content"]))),
    }


def assess(s, out, dest):
    totals = defaultdict(Counter)
    for scope, ts, labels in chats(s, True):
        index, docs = addresses(ts)
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        parent = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        requests = json.loads((out / "proposals" / name).read_text())["requests"]
        links = json.loads((out / "links" / name).read_text())
        pages = json.loads((out / "pages" / name).read_text())
        tasks = [(c, q) for c, qs in ast.literal_eval(labels).items() for q in qs]
        for (cat, q), row in zip(tasks, pages, strict=True):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, index)
            if status != "nonuser":
                continue
            need = {index[i][0] for i in flatten(raw)} & parent.keys()
            query = words(q["question"])
            eligibility = {
                k: evidence(query, docs, parent[k], k, requests, links) for k in need
            }
            for rate in RATES:

                def hits(policy, row=row, rate=rate):
                    return {k for p in row[policy][str(rate)] for k in p}

                seen = hits("wide")
                new = hits("extended")
                missing = need - seen
                for group in ("all", cat):
                    t = totals[rate, group]
                    t.update(
                        requests=1,
                        needed=len(need),
                        missing_sets=int(bool(missing)),
                        losses=len((need & seen) - new),
                        recovered=len(missing & new),
                        all_linked=int(
                            bool(missing)
                            and all(eligibility[k]["linked"] for k in missing)
                        ),
                        all_extended=int(
                            bool(missing)
                            and all(eligibility[k]["extended"] for k in missing)
                        ),
                    )
                    for k in missing:
                        t.update(eligibility[k])
                        t["recovered_with_vote"] += int(
                            k in new and eligibility[k]["extended"]
                        )
    keys = sorted(set().union(*totals.values()))
    save(
        dest,
        [
            dict(percent=rate, group=g, **{k: t[k] for k in keys})
            for (rate, g), t in totals.items()
        ],
    )


if __name__ == "__main__":
    assess(*map(Path, sys.argv[1:]))
