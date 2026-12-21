"""Explain the ordering proxy ceiling. This module sees keys and cannot retrieve."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from line_evidence_audit import words
from measure import save
from page import Reader
from sequence_score import chronology, ordered
from timeline_axes import keywords


def distinct(options):
    # Maximum bipartite matching between item slots and distinct reports.
    owner = {}

    def push(i, seen):
        for src in sorted(options[i]):
            if src in seen:
                continue
            seen.add(src)
            if src not in owner or push(owner[src], seen):
                owner[src] = i
                return True
        return False

    return sum(push(i, set()) for i in range(len(options)))


def reason(options):
    n = len(options)
    if not all(options):
        return "no_lexical_match"
    if distinct(options) < n:
        return "shared_source_required"
    if ordered(options) < n:
        return "receipt_order"
    return "complete"


def run(s, out):
    counts = defaultdict(Counter)
    for k, turns, meta in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        texts = {
            x["id"]: x["text"]
            for x in json.loads((out / "input" / (k + ".json")).read_text())["reports"]
        }
        r = Reader(s / "chain-reader-v1/final/chains", k)
        for qi, (cat, q) in enumerate(
            (c, q) for c, qs in ast.literal_eval(meta).items() for q in qs
        ):
            if cat != "event_ordering":
                continue
            state, refs = sources(q["source_chat_ids"], index)
            if state != "valid":
                continue
            walk = {r.keys[j] for j in r.orders["walk"][qi, :96]}
            all_words = {int(x[1:]): keywords(texts[x]) for x in refs}
            for mode, available in [("oracle", refs), ("walk", refs & walk)]:
                options = []
                for item in q["rubric"]:
                    wanted = words(item)
                    minimum = max(2, (len(wanted) + 1) // 2)
                    options.append(
                        {
                            j
                            for j, keys in all_words.items()
                            if "u" + str(j) in available
                            and len(keys & wanted) >= minimum
                        }
                    )
                groups = [[[x] for x in sorted(refs)]]
                view = {x: [(0, 0, texts[x])] for x in available}
                assert chronology(groups, q["rubric"], view) == (
                    ordered(options),
                    sum(map(bool, options)),
                )
                counts[mode, reason(options)].update(
                    n=1,
                    items=len(options),
                    possible=sum(map(bool, options)),
                    matching=distinct(options),
                    ordered=ordered(options),
                    all_cited=int(available == refs),
                )
    save(
        out / "reasons.csv",
        [dict(mode=m, reason=key, **v) for (m, key), v in sorted(counts.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
