"""Read only the graph, question, sealed selections and reporting cutoffs."""

import json
import sys
from datetime import datetime
from pathlib import Path

from claim_scope import clock_scope, effective, select
from clauses import csv_rows
from event_year import alternatives, consensus, inspect
from event_year_trial import walk
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional
from witness_gate import role

POLICIES = ("baseline", "caution", "role", "both", "unique")


def evaluate(bank, keys, t, ids, mode, checks):
    want = role(t) if t else ""
    output = {}
    for i in ids:
        x = bank[i]
        fields = effective(x, keys[x["turn"], x["start"], x["end"]], mode)
        multi = mode == "unique"
        j = select(want, fields, multi)
        checks.append([want, fields, multi, j])
        if j is None:
            continue
        # Keep the existing year check, including repetition and conflict rules.
        scoped = {**x, "blocked": False, "role": want, "dates": [x["dates"][j]]}
        state, stamp, _, _ = inspect([*bank, scoped], len(bank), t)
        if stamp:
            output[i] = (j, stamp, state)
    return output


def police(notes, lab):
    reports, spec = fictional(notes / "temporal-agreement")
    texts = {x["id"]: x for x in reports}
    ref = datetime.fromisoformat(spec["reference"])
    minutes = ref.hour * 60 + ref.minute
    prev = notes / "temporal-event-year"
    assert sha(prev / "police.csv") == next(
        r["sha256"] for r in csv_rows(prev / "seal.csv") if r["file"] == "police.csv"
    )
    for name in ("global", "local"):
        folder = lab / name
        folder.mkdir()
        rows = []
        for r in csv_rows(prev / "police.csv"):
            report = texts[r["report"]]
            reason, value = clock_scope(
                report["text"],
                minutes,
                int(report["received"]),
                r["mode"] == "bounded",
                name == "local",
            )
            rows.append(
                {**r, "reason": reason, "minute": "U" if value is None else value}
            )
        assert len(rows) == 80
        save(folder / "police.csv", rows)


def predict(s, notes, prior, lab):
    source = prior / "answer-decisions.csv"
    assert sha(source) == sha(notes / STUDY / source.name)
    frozen = {(x["name"], x["arm"], x["method"]): x for x in csv_rows(source)}
    digest = {x["scope"]: x["hash"] for x in csv_rows(lab / "graphs.csv")}
    checks = []
    options = []
    cases = []
    paths = {}
    last = None
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            file = lab / "roles" / (scope + ".json")
            assert sha(file) == digest.pop(scope)
            keys = {(t, lo, hi): v for t, lo, hi, v in load(file)}
            last = scope
        for mode in POLICIES:
            meta = {"name": n, "arm": arm, "policy": mode}
            sides = []
            for side, (target, ids) in enumerate(zip(targets, lists, strict=True)):
                choices = evaluate(bank, keys, target, ids, mode, checks)
                sides.append(choices)
                for i, (j, _, status) in choices.items():
                    options.append(
                        {
                            **meta,
                            "side": side,
                            "choice": i + 1,
                            "mention": j + 1,
                            "state": status,
                        }
                    )
            for method in ("qwen", "first"):
                old = frozen[n, arm, method]
                idx = [int(old[k]) - 1 for k in "ab"]
                a, b = [
                    choices.get(i, (None, None, None))[1]
                    for choices, i in zip(sides, idx, strict=True)
                ]
                key = len(cases)
                paths[key] = alternatives(a, b) if idx[0] != idx[1] else []
                cases.append(
                    ({**meta, "method": method}, bool(a and b and a[0] and b[0]))
                )
    assert len(cases) == 4000 and not digest
    save(lab / "options.csv", options)
    values = walk(prior, lab, paths)
    answers = []
    for key, (meta, full) in enumerate(cases):
        value = consensus(values[key])
        answers.append(
            {
                **meta,
                "checked": value if full and value is not None else "U",
                "conditional": value if value is not None else "U",
            }
        )
    save(lab / "answers.csv", answers)
    with (lab / "checks.jsonl").open("w") as f:
        for row in checks:
            print(json.dumps(row), file=f)
    police(notes, lab)
    save(
        lab / "seal.csv",
        [
            {"file": name, "sha256": sha(lab / name)}
            for name in (
                "graphs.csv",
                "options.csv",
                "answers.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "checks.jsonl",
                "global/police.csv",
                "local/police.csv",
            )
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
