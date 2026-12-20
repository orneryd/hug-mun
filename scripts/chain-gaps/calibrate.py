"""Historical, recorded model judgments only. Never create an API client."""

import hashlib
import math
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from finish import Cache
from judge import Judge, load, tasks
from line_evidence_audit import words
from measure import save
from timeline_axes import keywords


def run(s, notes, out):
    root = s / "beam-full-2026-12-17"
    cache = Cache(root)
    scores = {
        f"{r['split']}-{int(r['conversation']):02}-{int(r['question'])}": r
        for r in csv_rows(notes / "beam-full/scores.csv")
        if r["category"] == "event_ordering"
    }
    env = load(root / "upstream")
    test = env["llm_equivalence"]
    counts = Counter()

    def trace(first_paragraph, second_paragraph, llm):
        yes = test(first_paragraph, second_paragraph, llm)
        terms = words(first_paragraph)
        lexical = len(terms & keywords(second_paragraph)) >= max(
            2, (len(terms) + 1) // 2
        )
        counts[
            "both"
            if yes and lexical
            else "model_only"
            if yes
            else "words_only"
            if lexical
            else "neither"
        ] += 1
        return yes

    env["llm_equivalence"] = trace
    rows = []
    for folder in sorted((root / "data").glob("*/answers.json")):
        for loc, i, cat, q, answer in tasks(folder.parent):
            if cat != "event_ordering":
                continue
            old = scores.pop(f"{loc.name}-{i % 2 + 1}")
            assert hashlib.sha256(answer.encode()).hexdigest() == old["answer_sha"]
            counts.clear()
            judge = Judge(cache, f"{loc.name}-{i:02}")
            obj = env["event_ordering_score"](
                q["rubric"], answer.split("\n"), "llm", judge
            )
            assert math.isclose(obj["recall"], float(old["event_recall"]))
            assert math.isclose(obj["tau_norm"], float(old["tau"]))
            assert counts.total() == judge.calls
            rows.append(
                {
                    "name": f"{loc.name}-{i + 1}",
                    "pairs": judge.calls,
                    **{
                        k: counts[k]
                        for k in ("both", "model_only", "words_only", "neither")
                    },
                }
            )
    cache.conn.close()
    assert not scores and len(rows) == 200
    save(out / "calibration.csv", rows)
    print({k: sum(r[k] for r in rows) for k in rows[0] if k != "name"})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
