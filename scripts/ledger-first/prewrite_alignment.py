"""Replay pair equivalences in context; never send a fresh request."""

import sys
from pathlib import Path

from bridge_diagnostic import positions
from bridge_reader import STUDY as PRIOR
from clauses import csv_rows
from layout_audit import compare
from layout_judge import Evaluator, judge, rubrics
from measure import save, sha
from reader import digest, load


def inspect(s, notes, out):
    env = judge.load(s / "beam-full-2026-12-17/upstream")
    current = {(r["name"], r["arm"]): r for r in csv_rows(out / "grades.csv")}
    names = sorted({k for k, _ in current})
    old = {
        r["name"]: r
        for r in csv_rows(notes / PRIOR / "grades.csv")
        if r["arm"] == "linked"
    }
    olditems = {
        (r["name"], int(r["item"])): r
        for r in csv_rows(notes / PRIOR / "item-trace.csv")
        if r["arm"] == "linked"
    }
    events = {(r["name"], int(r["item"])): r for r in csv_rows(out / "events.csv")}
    rows = []
    for r in csv_rows(out / "answers.csv"):
        name, arm = r["name"], r["arm"]
        scope, num = name.rsplit("-", 1)
        cat, q = rubrics(s / "beam-full-2026-12-17/data", scope)[int(num) - 1]
        assert cat == "event_ordering"
        f = out / "answers" / (r["request"] + ".json")
        assert sha(f) == r["sha"]
        text = load(f)["text"]
        model = Evaluator(None, None, out / "judgments")
        ref, canon = env["align_with_llm"](
            reference=q["rubric"], system=text.split("\n"), llm=model
        )
        grade = current[name, arm]
        assert digest(model.calls) == grade["trace"] and ref == q["rubric"]
        aligned = positions(ref, canon)
        tp = len(set(ref) & set(canon))
        assert tp / (tp + aligned.count(0)) == float(grade["recall"])
        for i, pos in enumerate(aligned, 1):
            event = events[name, i]
            prior = olditems[name, i]
            rows.append(
                {
                    "name": name,
                    "item": i,
                    "arm": arm,
                    "stage": event["stage"],
                    "prior_visible": prior["shown"],
                    "prior_matched": int(int(prior["position"]) > 0),
                    "visible": event[arm],
                    "matched": int(pos > 0),
                    "position": pos,
                }
            )
    assert len(names) == 12
    save(out / "matched.csv", rows)
    save(
        out / "earlier.csv",
        [
            {
                "arm": arm,
                "metric": metric,
                **compare(
                    {
                        name: (
                            float(old[name][metric]),
                            float(current[name, arm][metric]),
                        )
                        for name in names
                    }
                ),
            }
            for arm in ("rank", "opening")
            for metric in ("recall", "tau", "precision")
        ],
    )


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
