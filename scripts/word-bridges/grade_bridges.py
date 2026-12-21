"""Post-seal scoring only. Keep search changes separate from relaxed matching."""

import ast
import json
import sys
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_units import matches, maximum, units
from line_evidence_audit import words
from measure import save
from page import Reader
from timeline_axes import keywords

from align import proposals
from retrieve_hints import load


def gaps(ref, parts, links, groups, back):
    targets = list(map(words, ref))
    buckets = {k: [[] for _ in targets] for k in ["strict", *links]}
    for a, b, text, _, _ in parts:
        source = back["u" + str(a >> 32)]
        found = keywords(text)
        for i, wanted in enumerate(targets):
            hits = len(wanted & found)
            missing = max(2, (len(wanted) + 1) // 2) - hits
            if missing <= 0:
                for opts in buckets.values():
                    opts[i].append((a, b))
            elif missing == 1 and hits:
                for name, link in links.items():
                    if any(proposals(link, groups, source, wanted, found)):
                        buckets[name][i].append((a, b))
    return buckets


def run(s, graph, out):
    spec = spec_from_file_location(
        "parent_assessment",
        Path(__file__).resolve().parents[1] / "parent-paths/audit.py",
    )
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ARMS = ("walk", "paired", "rotated")
    audit.run(s, out)
    totals = defaultdict(Counter)
    sequences = defaultdict(Counter)
    moves = defaultdict(Counter)
    paired = {}
    for k, ts, meta in chats(s, True):
        paired[k] = [0, 0]
        index = defaultdict(list)
        for j, t in enumerate(ts, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        labels = ast.literal_eval(meta)
        tasks = [(cat, q) for cat, qs in labels.items() for q in qs]
        r = Reader(s / "chain-reader-v1/final/chains", k)
        back = {
            x: i
            for i, p in enumerate(zip(r.keys, r.replies, strict=True))
            for x in p
            if x
        }
        with np.load(out / "orders" / (k + ".npz")) as data:
            orders = dict(data)
        links, _ = load(graph, k, r)
        groups = [r.episode[x] for x in r.keys]
        texts = {
            x["id"]: x["text"]
            for x in json.loads((graph / "input" / (k + ".json")).read_text())[
                "reports"
            ]
        }
        rows = json.loads(
            (s / "mention-units-v1/projected" / (k + ".json")).read_text()
        )["rows"]
        for qi, (cat, q) in enumerate(tasks):
            ids = q.get("source_chat_ids")
            state, refs = sources(ids, index)
            if state not in ("valid", "nonuser"):
                continue
            needed = {back[index[x][0]] for x in flatten(ids)}
            chosen = {arm: set(order[qi, :96]) for arm, order in orders.items()}
            base = chosen["walk"]
            for arm, seen in chosen.items():
                added = seen - base
                moves[arm].update(
                    n=1,
                    unchanged=int(base == seen),
                    added=len(added),
                    added_cited=len(added & needed),
                    lost_cited=len((base - seen) & needed),
                )
            paired[k][0] += int(needed <= chosen["paired"]) - int(
                needed <= chosen["rotated"]
            )
            paired[k][1] += 1
            if cat != "event_ordering":
                continue
            assert state == "valid"
            ref = q["rubric"]
            (other,) = [x["rubric"] for x in labels[cat] if x is not q]
            for arm, seen in [*chosen.items(), ("oracle", needed)]:
                parts = list(
                    units(texts, rows, sorted(refs & {r.keys[i] for i in seen}))
                )
                strict = matches(ref, parts)["passage"]
                sequences[arm].update(
                    n=1,
                    complete=int(strict == len(ref)),
                    matched=strict,
                    items=len(ref),
                )
                if arm not in ("walk", "oracle"):
                    continue
                for test, items in [("same", ref), ("other", other)]:
                    opts = gaps(items, parts, links, groups, back)
                    if test == "same":
                        assert maximum(opts["strict"]) == strict
                    for mode, vals in opts.items():
                        for direction in (
                            ["forward", "reverse"] if test == "same" else ["forward"]
                        ):
                            score = maximum(
                                vals if direction == "forward" else vals[::-1]
                            )
                            possible = all(vals)
                            totals[arm, test, direction, mode].update(
                                n=1,
                                complete=int(score == len(items)),
                                matched=score,
                                items=len(items),
                                lexical=int(possible),
                                new_lexical=int(possible and not all(opts["strict"])),
                                new_complete_from_gap=int(
                                    score == len(items) and not all(opts["strict"])
                                ),
                            )
    lo, hi = interval(paired)
    save(out / "movement.csv", [dict(arm=a, **v) for a, v in moves.items()])
    save(
        out / "contrast.csv",
        [
            {
                "net": sum(x for x, _ in paired.values()),
                "n": sum(n for _, n in paired.values()),
                "low": lo,
                "high": hi,
            }
        ],
    )
    save(out / "sequence.csv", [dict(arm=a, **v) for a, v in sequences.items()])
    save(
        out / "gaps.csv",
        [
            dict(arm=a, items_from=b, direction=c, matcher=d, **v)
            for (a, b, c, d), v in totals.items()
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
