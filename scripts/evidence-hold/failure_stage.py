"""Post-hoc failure localization. Run only after freezing the outputs."""

import ast
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from measure import save


def audit(s, out):
    runs = {
        r["scope"]: r["answers"]
        for r in map(json.loads, (out / "results.jsonl").read_text().splitlines())
    }
    stats = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        records = json.loads((out / "input" / (scope + ".json")).read_text())["reports"]
        slots = {r["id"]: {x["key"]: x["value"] for x in r["fields"]} for r in records}
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        tasks = [
            (cat, q) for cat, items in ast.literal_eval(labels).items() for q in items
        ]
        for (cat, q), result in zip(tasks, runs.pop(scope), strict=True):
            status, ids = sources(q.get("source_chat_ids"), index)
            if status != "valid":
                continue
            items = [slots[k] for k in ids]
            # Wide stores the baseline prefix followed by new lexical results in rank order.
            n = result["before"]
            simple = set(result["wide"][:n])
            guided = set(result["guided"][:n])
            hits = any(
                a[k] != b[k]
                for a, b in combinations(items, 2)
                for k in a.keys() & b.keys()
            )
            for group in (cat, "all"):
                c = stats[group]
                c["mapped"] += 1
                c["multiple_sources"] += len(ids) >= 2
                c["any_extracted"] += any(items)
                c["two_extracted"] += sum(map(bool, items)) >= 2
                c["competing_same_key"] += hits
                c["prefix_complete"] += ids <= simple
                c["guided_complete"] += ids <= guided
                c["only_prefix"] += ids <= simple and not ids <= guided
                c["only_guided"] += ids <= guided and not ids <= simple
                c["union_complete"] += ids <= set(result["wide"]) | set(
                    result["guided"]
                )
    assert not runs
    save(
        out / "diagnostic.csv",
        [{"category": cat, **c} for cat, c in sorted(stats.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
