"""Post hoc natural-language queries on the designed counterfactuals."""

import sys
from pathlib import Path

from measure import save
from quantity_audit import unique
from quantity_rules import ask
from quantity_trial import request, run_lean
from reader import load

QUESTIONS = [
    "How late was launch?",
    "How many days after approval did launch happen?",
    "How many days passed between launch and approval?",
    "How long did testing last?",
]


def main(lab, notes, prepare):
    folder = lab / "demo"
    folder.mkdir(exist_ok=True)
    typed = []
    keys = []
    frozen = load(lab / "frozen.json")
    for case in range(19, 23):
        for q in QUESTIONS:
            for arm in ("source", "guarded"):
                start = len(typed)
                for r in frozen:
                    if r["scope"] == "case" + str(case):
                        typed.append(request(r, arm, ask(q), 1))
                keys.append((case, q, arm, start, len(typed)))
    if prepare:
        run_lean(folder, typed)
        return
    assert typed == load(folder / "typed.json")
    vals = load(folder / "lean.json")
    assert vals == load(folder / "cypher.json")
    rows = []
    for case, q, arm, a, b in keys:
        answer = unique(y for _, y in vals[a:b])
        rows.append({"case": case, "question": q, "mode": arm, "days": answer})
    expected = [
        [4, 6, None, None],
        [4, 2, None, None],
        [4, None, None, None],
        [2, 7, None, 4],
    ]
    assert [r["days"] for r in rows if r["mode"] == "source"] == [
        v for group in expected for v in group
    ]
    save(notes / "demo.csv", rows)


if __name__ == "__main__":
    main(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[1] == "prepare")
