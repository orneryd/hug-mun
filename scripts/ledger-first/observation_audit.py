"""Post-ingestion comparisons. No reference labels in the classifier or packer."""

import sys
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from clauses import csv_rows
from measure import save, sha
from observation_exposure import exposed
from observation_trial import infer
from reader import digest, load
from temporal_evaluate import CORRECTED, SCOPES, compare, pickup


def controls(lab, notes):
    typed = load(lab / "typed.json")
    outcome = load(lab / "cypher.json")
    assert outcome == load(lab / "lean.json") == list(map(infer, typed))
    labels = list(csv_rows(notes / "expected.csv"))
    rows = []
    for i, (x, result, y) in enumerate(
        zip(typed[139:163], outcome[139:163], labels, strict=True), 1
    ):
        assert int(y["case"]) == i
        want = (
            [date.fromisoformat(y[k]).toordinal() for k in ("start", "stop")]
            if y["start"]
            else None
        )
        naive = [x["day"] - x["days"], x["day"]]
        r = {
            "case": i,
            "role": x["role"],
            "mode": x["convention"],
            "start": date.fromordinal(result[0]).isoformat() if result else "",
            "stop": date.fromordinal(result[1]).isoformat() if result else "",
        }
        for name, pair in (
            ("naive", naive),
            ("role_only", naive if x["role"] == "E" else None),
            ("source", infer(x | {"role": "E"})),
            ("guarded", result),
        ):
            r[name] = (
                ("exact" if want else "withheld")
                if pair == want
                else ("wrong" if want else "invented")
            )
        rows.append(r)
    assert len(rows) == 24
    for method in ("naive", "role_only", "source", "guarded"):
        print(method, Counter(r[method] for r in rows))
    save(notes / "controls.csv", rows)
    for file in ("decisions-ingest.csv", "decisions.csv", "support.csv"):
        (notes / file).write_bytes((lab / file).read_bytes())
    for group in (None, SCOPES):
        r = [
            x
            for x in csv_rows(lab / "decisions.csv")
            if not group or x["name"].rsplit("-", 1)[0] in group
        ]
        print(
            "exposure",
            len(r),
            sum(int(x["changed"]) for x in r),
            Counter("".join(x["roles"] for x in r)),
        )


def scored(lab, prior, base, overlay, notes):
    controls(lab, notes)
    for file in ("coverage.csv", "grades.csv"):
        old = {r["name"]: r for r in csv_rows(prior / file) if r["arm"] == "spans"}
        assert old == {
            r["name"]: r for r in csv_rows(lab / file) if r["arm"] == "spans"
        }
    for file, names, arms in (
        ("grades.csv", None, ["spans", "neutral", "observed"]),
        ("exposed.csv", exposed(lab), ["neutral", "observed"]),
    ):
        records = {(x["name"], x["arm"]): x for x in csv_rows(lab / file)}
        assert len(records) == (22 if names is None else len(names)) * len(arms)
        answers = set()
        judgments = set()
        for name, arm, item in pickup(lab, arms, names):
            row = records.pop((name, arm))
            assert (
                digest(item["evidence"]) == row["packet"]
                and len(item["evidence"]) <= 16000
            )
            key = digest(item)
            answers.add(key)
            answer = load(lab / "answers" / (key + ".json"))
            assert (
                row["answer_hash"] == digest(answer["text"])
                and row["finish"] == answer["finish"] == "stop"
            )
            scope, j = name.rsplit("-", 1)
            ids = set()
            for field, path in [("original", base / "data"), ("corrected", overlay)]:
                q = load(path / scope / "rubrics.json")["temporal_reasoning"][
                    int(j) - 1
                ]
                assert q["question"] == item["question"]
                k = digest(
                    {
                        "question": q["question"],
                        "reference": q["answer"],
                        "rubric": q["rubric"],
                        "response": answer["text"],
                    }
                )
                ids.add(k)
                judgments.add(k)
                grade = load(lab / "grades" / (k + ".json"))
                assert grade["finish"] == "stop" and grade["credit"] == float(
                    row[field]
                )
            assert (len(ids) == 2) == (name in CORRECTED)
        assert not records
        for folder, keys in [("answers", answers), ("grades", judgments)]:
            print(
                file,
                folder,
                len(keys),
                "new",
                sum(not (prior / folder / (k + ".json")).exists() for k in keys),
            )
        for arm in arms:
            print(
                file,
                arm,
                [
                    sum(float(r[f]) for r in csv_rows(lab / file) if r["arm"] == arm)
                    for f in ("original", "corrected")
                ],
            )
    with TemporaryDirectory(dir=lab) as tmp:
        dest = Path(tmp)
        for file in ("coverage.csv", "grades.csv"):
            save(dest / file, [r for r in csv_rows(lab / file) if r["arm"] != "spans"])
        compare(dest, ["neutral", "observed"])
        matched = list(csv_rows(dest / "comparisons.csv"))
        primary = list(csv_rows(lab / "comparisons.csv"))
        save(
            notes / "comparisons.csv",
            [
                r
                for r in primary + matched
                if r["arm"] == "observed"
                and r["metric"] in ("complete", "all_dates", "original", "corrected")
            ],
        )
    for file in ("grades.csv", "exposed.csv"):
        (notes / file).write_bytes((lab / file).read_bytes())
    files = [
        "typed.json",
        "roles.json",
        "quotes.json",
        "cypher.json",
        "lean.json",
        "coverage.csv",
    ] + [a + "/packets.json" for a in ("spans", "neutral", "observed")]
    save(notes / "hashes.csv", [{"file": f, "sha256": sha(lab / f)} for f in files])


if __name__ == "__main__":
    {"controls": controls, "scored": scored}[sys.argv[1]](*map(Path, sys.argv[2:]))
