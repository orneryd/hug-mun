"""Strict text scoring, without interpreting or cleaning partial model answers."""

import re
import sys
from pathlib import Path

from attach_score import reference
from measure import save
from reader import load
from resolve_audit import labels


def score(s, out):
    rows = {r["key"]: r for r in load(out / "panel.json")}
    mapped = {}
    for n, q, _, groups in labels(s / "beam-full-2026-12-17"):
        scope, j = n.rsplit("-", 1)
        alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")[
            "temporal_reasoning"
        ][int(j) - 1]
        assert q["source_chat_ids"] == alt["source_chat_ids"]
        if groups:
            for side, a, b in zip("ab", reference(q), reference(alt), strict=True):
                assert a == b
                if a:
                    mapped[n + side] = f"{a[1]:02d}-{a[2]:02d}"
    reports = {
        "r01": "drift",
        "r05": "weave",
        "r08": "cross the line",
        "r10": "cross the line",
    }
    result = []
    for mode in ["base", "ternary", "hgrn"]:
        p = load(out / ("free-" + mode + ".json"))
        assert len(p) == 60 and len([k for k in p if k.startswith("r")]) == 20
        use = [k for k in p if k in mapped]
        valid = {k: {f"{m:02d}-{d:02d}" for _, _, m, d in rows[k]["meta"]} for k in use}
        for arm in ["plain", "rrf", "linear", "index"]:
            pick = {k: y[arm] for k, y in p.items()}
            empty = [pick[k] for k in p if k.startswith("r") and k not in reports]
            result.append(
                {
                    "mode": mode,
                    "arm": arm,
                    "mapped": len(use),
                    "available": sum(mapped[k] in valid[k] for k in use),
                    "exact": sum(pick[k] == mapped[k] for k in use),
                    "leading_date": sum(
                        bool(re.match(r"^\d\d-\d\d(?!\d)", pick[k])) for k in use
                    ),
                    "leading_exact": sum(
                        bool(re.match("^" + mapped[k] + r"(?!\d)", pick[k]))
                        for k in use
                    ),
                    "unsupported": sum(
                        bool(re.fullmatch(r"\d\d-\d\d", pick[k]))
                        and pick[k] not in valid[k]
                        for k in use
                    ),
                    "invalid": sum(
                        pick[k] != "X" and not re.fullmatch(r"\d\d-\d\d", pick[k])
                        for k in use
                    ),
                    "abstain": sum(pick[k] == "X" for k in use),
                    "changed": sum(pick[k] != p[k]["plain"] for k in use),
                    "movement": sum(pick[k] == u for k, u in reports.items()),
                    "movement_casefold": sum(
                        pick[k].casefold() == u for k, u in reports.items()
                    ),
                    "false_casefold": sum(
                        y.casefold() in reports.values() for y in empty
                    ),
                    "correct_refusal": empty.count("X"),
                    "false_movement": sum(y in reports.values() for y in empty),
                    "other": sum(y != "X" and y not in reports.values() for y in empty),
                }
            )
    save(out / "free.csv", result)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
