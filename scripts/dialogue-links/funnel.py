"""Score the availability of cited replies and a direct speaker rule after the freeze."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from dual_pack import flatten, sources
from identity_slots_dates import verify
from measure import save
from reader import load

from contained import DIRECT
from dialogue_pack import chats


def run(s, notes, out):
    verify(notes, out, "seal.csv", "dialogue-links")
    verify(notes, out, "rank-seal.csv", "dialogue-links")
    original = {(r["name"], r["arm"]): r for r in csv_rows(out / "detail.csv")}
    counts = defaultdict(Counter)
    route = Counter()
    for scope, turns, labels in chats(s, True):
        f = scope + ".json"
        plans = load(out / "pack" / f)
        ranks = load(out / "rank" / f)
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        for j, (q, m, (cat, t)) in enumerate(zip(blind, ranks, tasks, strict=True), 1):
            name = scope + "-" + str(j)
            assert q["question"] == t["question"]
            use = bool(DIRECT.search(q["question"]))
            after = original[name, "focused" if use else "history"]
            before = original[name, "history"]
            route.update(
                questions=1,
                selected=int(use),
                selectedWithAssistant=int(use and int(after["assist"]) > 0),
                complete=int(after["complete"]),
                additional=int(after["complete"]) - int(before["complete"]),
                ordered=int(after["ordered"]),
                seen=int(after["seen"]),
            )
            raw = t.get("source_chat_ids")
            if sources(raw, index)[0] != "nonuser":
                continue
            cited = {index[z][0] for z in flatten(raw)}
            wanted = {"u" + str(int(k[1:]) - 1) for k in cited if k.startswith("a")}
            for stage, pool in (
                ("history24", m["seed"]),
                ("reply24", m["second"]),
                ("both", m["clips"]),
                ("flat16", m["Flat"][:16]),
                ("guided16", m["Joint"][:16]),
                ("shown", m["Joint"][: plans[name]["width"]]),
            ):
                found = wanted.intersection(pool)
                if stage == "shown":
                    assert len(found) == int(original[name, "focused"]["seen"])
                for sector in ("all", cat):
                    counts[sector, stage].update(
                        questions=1,
                        targets=len(wanted),
                        found=len(found),
                        any=int(bool(found)),
                        all_replies=int(len(found) == len(wanted)),
                    )
    save(
        out / "stages.csv",
        [dict(category=k, stage=m, **v) for (k, m), v in sorted(counts.items())],
    )
    save(out / "direct.csv", [route])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
