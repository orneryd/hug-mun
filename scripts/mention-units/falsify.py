"""Sensitivity checks on keys after selection. No cross-question data in retrieval."""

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
from timeline_axes import keywords

from grade_units import matches, units


def hits(text, ref):
    bank = keywords(text)
    return {
        i
        for i, target in enumerate(ref)
        if len(bank & target) >= max(2, (len(target) + 1) // 2)
    }


def run(s, graph, out):
    counter = defaultdict(Counter)
    inventory = defaultdict(Counter)
    for k, turns, meta in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        pages = json.loads((out / "pages" / (k + ".json")).read_text())
        rows = json.loads((graph / "projected" / (k + ".json")).read_text())["rows"]
        texts = {
            r["id"]: r["text"]
            for r in json.loads((graph / "input" / (k + ".json")).read_text())[
                "reports"
            ]
        }
        challenged = Reader(s / "chain-reader-v1/final/chains", k).challenges
        tasks = [
            (cat, q) for cat, items in ast.literal_eval(meta).items() for q in items
        ]
        qs = [(i, q) for i, (cat, q) in enumerate(tasks) if cat == "event_ordering"]
        assert len(qs) == 2
        for pos, (qi, q) in enumerate(qs):
            status, refs = sources(q["source_chat_ids"], index)
            if status != "valid":
                continue
            ref = q["rubric"]
            other = qs[1 - pos][1]["rubric"]
            for cap, available in [
                ("96", refs & set(pages[qi]["sources"])),
                ("oracle", refs),
            ]:
                parts = list(units(texts, rows, sorted(available)))
                real = matches(ref, parts)
                gained = real["passage"] == len(ref) > real["report"]
                for mode, target in [
                    ("original", ref),
                    ("reversed", ref[::-1]),
                    ("rotated", other),
                ]:
                    scored = matches(target, parts)
                    for arm in ("report", "action", "passage"):
                        ok = int(scored[arm] == len(target))
                        counter[cap, mode, arm].update(
                            n=1,
                            complete=ok,
                            matched=scored[arm],
                            items=len(target),
                            gained_subset=int(gained),
                            also_complete=ok * int(gained),
                        )
                wanted = list(map(words, ref))
                for mode in ["candidate", "stated"]:
                    c = inventory[cap, mode]
                    n = dated = pairs = aligned = against = 0
                    for src in available:
                        data = rows[src]
                        actions = {
                            h: (a, b) for a, b, heads in data["parts"] for h in heads
                        }
                        held = src in challenged
                        for left, right, _, _, _, flags in data["edges"]:
                            if mode == "stated" and (flags or held):
                                continue
                            n += 1
                            a, b = actions[left]
                            x, y = actions[right]
                            if (a, b) == (x, y):
                                continue
                            earlier = hits(texts[src][a:b], wanted)
                            later = hits(texts[src][x:y], wanted)
                            yes = any(i < j for i in earlier for j in later)
                            no = any(i > j for i in earlier for j in later)
                            aligned += yes
                            against += no
                            pairs += yes or no
                        dated += sum(
                            mode == "candidate" or (not d[-1] and not held)
                            for d in data["dates"]
                        )
                    c.update(
                        n=1,
                        with_link=int(n > 0),
                        links=n,
                        pair_supported=pairs,
                        same_order=aligned,
                        other_order=against,
                        with_date=int(dated > 0),
                        dates=dated,
                    )
    save(
        out / "controls.csv",
        [dict(cap=cap, control=m, arm=a, **v) for (cap, m, a), v in counter.items()],
    )
    save(
        out / "attachment.csv",
        [dict(cap=cap, mode=m, **v) for (cap, m), v in inventory.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
