"""Build private, text-only model inputs. Grading is a separate process."""

import json
import re
import sys
from itertools import combinations
from pathlib import Path

from identity_slots_dates import verify
from measure import save, sha
from reader import load


def clean(text):
    text = re.sub(
        r"^\s*(?:the\s+)?(?:llm\s+)?(?:response|answer)\s+(?:should|must)\s+(?:mention|include)\s*:?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return re.sub(r"^\s*(?:[-*] |\d+[.)]\s+)", "", text).replace("**", "").strip()


def write_pairs(out, rows):
    texts = {}
    for r in rows:
        a, b = clean(r.pop("a")), clean(r.pop("b"))
        r["ab"] = texts.setdefault((a, b), len(texts))
        r["ba"] = texts.setdefault((b, a), len(texts))
    (out / "text.json").write_text(json.dumps(list(texts)))
    (out / "rows.json").write_text(json.dumps(rows))
    save(
        out / "inputs.csv",
        [
            {"file": name, "sha256": sha(out / name)}
            for name in ("text.json", "rows.json")
        ],
    )
    print(len(rows), len(texts))


def history(s, out):
    rows = []
    for file in sorted((s / "beam-full-2026-12-17/data").glob("*/answers.json")):
        questions = load(file.parent / "rubrics.json")
        pairs = [(cat, q) for cat, qs in questions.items() for q in qs]
        for n, (answer, (cat, q)) in enumerate(zip(load(file), pairs, strict=True), 1):
            if cat != "event_ordering":
                continue
            for i, line in enumerate(answer.split("\n")):
                for j, ref in enumerate(q["rubric"]):
                    rows.append(
                        {
                            "name": f"{file.parent.name}-{n}",
                            "i": i,
                            "j": j,
                            "a": line,
                            "b": ref,
                        }
                    )
    assert len({r["name"] for r in rows}) == 200
    write_pairs(out, rows)


def reports(notes, prior, out):
    vehicle = prior / "vehiclesRun"
    verify(notes, vehicle, "revision-seal.csv", "revision-groups")
    texts = load(vehicle / "revisions.json")["sources"]
    write_pairs(
        out,
        [
            {"first": k, "second": m, "a": texts[k], "b": texts[m]}
            for k, m in combinations(sorted(texts), 2)
        ],
    )


if __name__ == "__main__":
    {"history": history, "reports": reports}[sys.argv[1]](*map(Path, sys.argv[2:]))
