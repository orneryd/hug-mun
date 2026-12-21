"""Retrospective cost and parent checks on the original wide reader only."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from page import Reader
from prefix_limits import limits
from read_slot import words

from topics import CAP


def audit(s, prior, out, dest):
    stats = defaultdict(Counter)
    for scope, turns, meta in chats(s, True):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        index, docs = addresses(turns)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        total = sum(fees.values())
        first = json.loads((prior / "results" / name).read_text())
        paths = json.loads((out / "pages" / name).read_text())
        parent = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for (cat, q), base, pages in zip(tasks, first, paths, strict=True):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, index)
            if status not in ("valid", "nonuser"):
                continue
            query = words(q["question"])
            need = {index[x][0] for x in flatten(raw)}
            required = sum(fees[k] for k in need)
            order = base[CAP]["full"]["opened"] + [
                k for page in pages["wide"] for k in page
            ]
            for rate, seen, used in [
                *limits(order, fees, total),
                (100, set(order), sum(fees[k] for k in order)),
            ]:
                missing = need - seen
                if not missing:
                    continue
                replies = missing & parent.keys()
                reply_budget = sum(fees[k] for k in seen if k in parent)
                target_cost = sum(fees[k] for k in need if k in parent)
                for group in ("all", cat):
                    stats[rate, group].update(
                        incomplete=1,
                        missing=len(missing),
                        replies=len(replies),
                        parent_seen=sum(parent[k] in seen for k in replies),
                        parent_cited=sum(parent[k] in need for k in replies),
                        reply_no_match=sum(
                            not query & words(docs[k]["content"]) for k in replies
                        ),
                        neither_matches=sum(
                            not query
                            & (
                                words(docs[k]["content"])
                                | words(docs[parent[k]]["content"])
                            )
                            for k in replies
                        ),
                        all_required_over_budget=int(
                            required > min(total * rate // 100, 2176000)
                        ),
                        replies_only=int(replies == missing),
                        replies_over_used_bytes=int(
                            replies == missing and target_cost > reply_budget
                        ),
                        all_parents_seen=int(
                            replies == missing
                            and all(parent[k] in seen for k in replies)
                        ),
                    )
    save(dest, [dict(percent=p, group=g, **row) for (p, g), row in stats.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
