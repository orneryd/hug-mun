"""Check sealed continuations per question. No grading-time early stops reach selection."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from grade_spans import delivered, targets
from incident_cursor import grade
from inventory import addresses
from measure import save
from page import Reader
from topics import PAGE

from grade_delta import CUTS


def score(s, prior, out):
    stats = defaultdict(Counter)
    details = defaultdict(Counter)
    hist = defaultdict(Counter)
    last = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        owner = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        ix, docs = addresses(ts)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (cat, q, alt)
            for cat, qs in ast.literal_eval(meta).items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        packets = json.loads((prior / "pages" / name).read_text())
        rows = json.loads((out / "pages" / name).read_text())
        for (cat, q, alt), packet, row in zip(tasks, packets, rows, strict=True):
            raw = q.get("source_chat_ids")
            assert (
                raw == alt.get("source_chat_ids") and q["question"] == alt["question"]
            )
            status, _ = sources(raw, ix)
            need = (
                {ix[i][0] for i in flatten(raw)}
                if status in ("valid", "nonuser")
                else set()
            )
            base = packet["first"] + packet["more"]["direct"]
            cost = sum(fees[k] for k in packet["more"]["direct"])
            panels = (
                targets([("original", q), ("corrected", alt)], need, docs, owner)
                if status == "nonuser"
                else {}
            )
            outcomes = {}
            for arm, pages in row.items():
                stamp = {k: 0 for k in base}
                spend = [cost]
                for j, page in enumerate(pages, 2):
                    total = sum(fees[k] for k in page)
                    assert total <= PAGE
                    spend.append(total + spend[-1])
                    for k in page:
                        assert k not in stamp
                        stamp[k] = j
                assert all(fees[k] > PAGE for k in fees.keys() - stamp.keys())
                if not need:
                    continue
                assert need <= stamp.keys()
                for cut in CUTS[1:]:
                    j = len(pages) + 1 if cut == "end" else cut
                    found = sum(stamp[k] <= j for k in need)
                    ok = int(found == len(need))
                    outcomes[arm, cut] = ok
                    for group in ("all", cat):
                        stats[arm, group, cut].update(
                            n=1,
                            complete=ok,
                            found=found,
                            required=len(need),
                            extra_bytes=spend[min(len(pages), j - 1)],
                        )
                last_page = max(stamp[k] for k in need)
                for group in ("all", cat):
                    last[arm, group][last_page] += 1
                for (version, metric), panel in panels.items():
                    if panel:
                        seen = {k for k in need if stamp[k] <= 16}
                        got = sum(delivered(loc, seen, {}) for loc in panel.values())
                        details[arm, version, metric].update(
                            n=1,
                            complete=int(got == len(panel)),
                            found=got,
                            required=len(panel),
                        )
            if need:
                for arm in ("balance", "first", "rank"):
                    for g in ("all", "summarization", "event_ordering"):
                        hist[scope][16, arm + "_" + g, "direct"] += (
                            outcomes[arm, 16] - outcomes["direct", 16]
                        ) * int(g in ("all", cat))
    bootstrap(hist, out)
    save(
        out / "turns.csv",
        [dict(arm=a, group=g, pages=c, **t) for (a, g, c), t in stats.items()],
    )
    save(
        out / "details.csv",
        [dict(arm=a, version=v, metric=m, **t) for (a, v, m), t in details.items()],
    )
    save(
        out / "last.csv",
        [
            {"arm": a, "group": g, "already_or_first": c[0], "max_page": max(c)}
            for (a, g), c in last.items()
        ],
    )
    grade(out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
