"""Post hoc diagnostic. Never modifies the primary evidence or reader prompts."""

import re
import sys
from collections import Counter
from pathlib import Path

from clock_dates import STAMP, dates
from endpoint_refs import clauses, mask
from measure import save
from reader import load
from resolve_trial import check_lean, infer, stated

REQUEST = re.compile(
    r",\s+(?:what|how|can you|could you|should I|was that|do you|any tips)\b",
    re.IGNORECASE,
)
UNCERTAIN = re.compile(
    r"\b(?:if|might|maybe|suppose|would|could|did I|was I|should I|will I|can I|or|actually|instead|correction)\b",
    re.IGNORECASE,
)


def assertion(text):
    if not text.endswith("?") or len(STAMP.findall(text)) != 1:
        return text
    cut = REQUEST.search(text)
    if not cut or UNCERTAIN.search(text) or not STAMP.search(text[: cut.start()]):
        return text
    return text[: cut.start()]


def prepare(root, lab):
    selected = load(lab / "selected.json")
    rows = load(lab / "typed.json")[1:400:2]
    counts = Counter()
    for (name, pair), r in zip(selected.items(), rows, strict=True):
        if not infer(r)[0]:
            continue
        raw = dict(load(root / "inputs" / (r["scope"] + ".json")))
        for k, s in zip("AB", pair, strict=True):
            turn = r["turn" + k]
            c = s["choices"][r["slot" + k] - 1]
            text = clauses(re.sub(r"\s*->->\s*[\d,]+\s*$", "", raw[turn]).strip())[
                c["index"]
            ]
            assert mask(text) == c["text"]
            prefix = assertion(text)
            if prefix != text:
                counts["split"] += 1
                assert not r["day" + k]
                r["day" + k] = stated(r["scope"], turn, s["reference"], prefix)
                counts["added"] += int(bool(r["day" + k]))
    folder = lab / "suffix"
    folder.mkdir(exist_ok=True)
    check_lean(folder, rows)
    print(counts, Counter((r["dayA"] > 0, r["dayB"] > 0) for r in rows))


def score(base, lab, notes):
    folder = lab / "suffix"
    outputs = load(folder / "cypher.json")
    rows = load(folder / "typed.json")
    assert outputs == load(folder / "lean.json") == list(map(infer, rows))
    records = []
    for name, r, (_, gap), old in zip(
        load(lab / "selected.json"),
        rows,
        outputs,
        load(lab / "typed.json")[1:400:2],
        strict=True,
    ):
        if r == old:
            continue
        scope, j = name.rsplit("-", 1)
        q = load(base / "data" / scope / "rubrics.json")["temporal_reasoning"][
            int(j) - 1
        ]
        target = [[d for _, _, d in dates(v) if d] for v in q["time_points"]]
        exact = [[r["dayA"]], [r["dayB"]]] == target
        records.append(
            {
                "name": name,
                "days": gap,
                "first": int(bool(r["dayA"])),
                "second": int(bool(r["dayB"])),
                "matches_ordered_dates": int(exact),
            }
        )
    save(notes / "suffix.csv", records)
    print(records)


if __name__ == "__main__":
    {"prepare": prepare, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
