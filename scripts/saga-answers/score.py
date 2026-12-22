"""Compare source addresses after sealing responses. No language model judging."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses


def load(file):
    return json.loads(file.read_text())


def grade(s, out):
    data = load(out / "input.json")
    name = data["id"]
    index, docs = addresses(next(ts for k, ts, _ in chats(s, False) if k == name))
    assert list(docs) == [r[0] for r in data["rows"]]
    probes = [load(out / f"router-{bits}.json") for bits in (8, 2)]
    for src in ("beam-full-2026-12-17/data", "event-spans-v1/corrected"):
        ref = load(s / src / name / "rubrics.json")
        qs = [q for group in ref.values() for q in group]
        scores = Counter()
        notes = []
        for i, (case, q) in enumerate(zip(data["cases"], qs, strict=True)):
            assert q["question"] == case["question"]
            plain = load(out / f"plain-{i:02}.json")
            long = out / f"long-{i:02}.json"
            alt = load(long) if long.exists() else plain
            scores["done"] += alt["stop"] == "eos"
            raw = q.get("source_chat_ids")
            state, want = sources(raw, index)
            if state == "nonuser":
                want = {index[k][0] for k in flatten(raw)}
            scores[state] += 1
            notes.append(
                [case["question"], q, sorted(want), alt["text"], [d[i] for d in probes]]
            )
            if state not in ("valid", "nonuser"):
                continue
            scores["mapped"] += len(want)
            for arm, item in zip(("int8", "ternary"), probes, strict=True):
                order = item[i].get("order", [])
                for n in (1, 5, 10):
                    scores[arm + str(n)] += len(want.intersection(order[:n]))
            for arm, item in (("plain", plain), ("retry", alt)):
                cited = set(re.findall(r"\b[ua]\d+\b", item["text"]))
                scores[arm] += len(want & cited)
                scores[arm + "all"] += want <= cited
                scores[arm + "badID"] += len(cited - docs.keys())
        print(src, dict(scores))
        (out / (src.split("/")[0] + "-review.json")).write_text(json.dumps(notes))
    for bits in (8, 2):
        model = f"router-{bits}"
        fn = out / (model + "-live.jsonl")
        if not fn.exists():
            continue
        from ordinary_reports import table

        labels = table(
            Path(__file__).resolve().parents[2]
            / "notes/ai-generated/temporal-agreement/routes-key.csv"
        )
        c = Counter()
        for stage, key, r in map(json.loads, fn.open()):
            if r["op"] in ("live", "raw"):
                c[r["op"], stage] += int(
                    r["text"] == f'Status "{labels[key]["pattern"]}" ["{key}"]'
                )
        print(model, c)


if __name__ == "__main__":
    grade(*map(Path, sys.argv[1:]))
