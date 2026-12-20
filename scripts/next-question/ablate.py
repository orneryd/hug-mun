"""Exploratory report interference test using synthetic data only."""

import json
import sys
from hashlib import sha256
from itertools import combinations
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from reader import load

from wording import generate_all, matches


def cross(tasks):
    reports = {
        r["id"].split("-")[1]: r["report"]
        for r in tasks
        if r["id"].startswith("arrival-")
    }
    assert len(reports) == len(set(reports.values())) == 7
    reports.update(
        withheld="",
        blank=next(r["report"] for r in tasks if r["id"].startswith("control-")),
    )
    rows = [
        {"id": f"{name}-{a}{b}", "positions": [a, b], "report": report}
        for name, report in reports.items()
        for a, b in combinations(range(1, 6), 2)
    ]
    return sorted(rows, key=lambda row: sha256(row["id"].encode()).digest())


def run(notes, out, model=None):
    verify(notes, out, "task-seal.csv", "next-question")
    tasks = cross(load(out / "tasks.json"))
    folder = out / "ablation"
    if model:
        folder.mkdir()
        generate_all(tasks, folder, model)
    raw = folder / "wording.csv"
    data = csv_rows(raw) if raw.exists() else load(out / "cross.json")
    if raw.exists():
        (out / "cross.json").write_text(json.dumps(data, indent=2) + "\n")
    rows = {(r["arm"], r["id"]): r for r in data}
    assert len(rows) == len(data) == 2 * len(tasks)
    results = []
    for arm in ("free", "grammar"):

        def valid(item, arm=arm):
            r = rows[arm, item["id"]]
            return int(r["finish"] == "stop" and matches(r["text"], item["positions"]))

        scores = {item["id"]: valid(item) for item in tasks}
        for name in (
            "reports",
            "withheld",
            "blank",
            *sorted({i.split("-")[0] for i in scores if i.startswith("r")}),
        ):
            keys = [
                k
                for k in scores
                if k.startswith("r" if name == "reports" else name + "-")
            ]
            pairs = [(scores[k], scores["withheld-" + k.split("-")[1]]) for k in keys]
            results.append(
                {
                    "arm": arm,
                    "source": name,
                    "n": len(keys),
                    "exact": sum(a for a, b in pairs),
                    "has_question_mark": sum("?" in rows[arm, k]["text"] for k in keys),
                    "truncated": sum(rows[arm, k]["finish"] != "stop" for k in keys),
                    "exact_withheld": sum(b for a, b in pairs),
                    "improved_when_withheld": sum(a < b for a, b in pairs),
                    "worse_when_withheld": sum(a > b for a, b in pairs),
                }
            )
    save(out / "interference.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
