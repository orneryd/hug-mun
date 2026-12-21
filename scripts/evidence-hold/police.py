"""Separate known-at snapshot checks from injected overlap pressure tests."""

import csv
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from local_reader import local
from measure import save

from review import review


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def fixtures(notes, out):
    reports = {r["id"]: r for r in read(notes / "temporal-agreement/reports.csv")}
    for r in read(notes / "temporal-answer-spans/police/choices.csv"):
        if r["updates"] != "none":
            continue
        key = r["report"]
        candidates = r["possible"].split()
        dt = datetime(2000, 1, 1, tzinfo=UTC) + timedelta(minutes=int(r["cut"]))
        # The synthetic clock describes the snapshot, never incident time.
        period = {"lo": dt.isoformat(), "hi": (dt + timedelta(minutes=1)).isoformat()}
        for challenge in (False, True):
            if challenge and len(candidates) != 1:
                continue
            obs = [
                {
                    "id": "s",
                    "text": reports[key]["text"],
                    "fields": [{"key": "alternatives", "value": r["possible"]}],
                }
            ]
            for i, value in enumerate(candidates + (["other"] if challenge else [])):
                f = {"key": "identity", "value": value}
                obs.append(
                    {
                        "id": f"a{i}",
                        "text": "candidate vehicle " + value,
                        "fields": [f, dict(f, **period)]
                        if len(candidates) == 1
                        else [],
                    }
                )
            scope = f"{r['stage']}-{key}-{int(challenge)}"
            case = {
                "scope": scope,
                "reports": obs,
                "lookup": "identity" if len(candidates) == 1 else "alternatives",
                "questions": [{"text": "candidate vehicle", "base": ["s"]}],
            }
            path = out / (scope + ".json")
            path.write_text(json.dumps(case))
            yield path


def evaluate(notes, out, model):
    folder = out / "fiction"
    folder.mkdir()
    files = list(fixtures(notes, folder))
    answers = []
    with (
        local(model, folder) as api,
        subprocess.Popen(
            [out / "graph", *files],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as proc,
    ):
        try:
            for line in proc.stdout:
                row = json.loads(line)
                if "ask" in row:
                    vote = review(api, row["ask"])
                    print(vote["vote"] == "Y", file=proc.stdin, flush=True)
                    with (folder / "votes.jsonl").open("a") as f:
                        print(json.dumps(vote), file=f)
                else:
                    answers.append(row)
            assert proc.wait() == 0 and len(answers) == len(files)
        finally:
            if proc.poll() is None:
                proc.terminate()
    (folder / "answers.json").write_text(json.dumps(answers))
    gold = {
        r["id"]: r["entity"]
        for r in read(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    summary = []
    for phase in ("arrival", "final"):
        correct = wrong = held = blocked = 0
        seen = set()
        for row in answers:
            stage, key, challenge = row["scope"].split("-")
            if stage != phase:
                continue
            answer = row["answers"][0]
            assert answer["reached"] == row["reports"] - 1
            if int(challenge):
                assert row["overlap"] == row["cardinality"] == 1
                assert not row["current"] and not row["interval"]
                assert len(answer["pairs"]) == 2
                blocked += 1
            else:
                seen.add(key)
                assert row["overlap"] == row["cardinality"] == 0
                if row["interval"]:
                    assert row["interval"] == row["current"]
                    correct += row["current"] == gold[key]
                    wrong += row["current"] != gold[key]
                else:
                    assert len(row["current"].split()) > 1
                    held += 1
        assert seen == gold.keys() and correct + wrong + held == 18
        summary.append(
            {
                "stage": phase,
                "correct": correct,
                "wrong": wrong,
                "ambiguous": held,
                "real_conflicts": 0,
                "synthetic_cases_held": blocked,
            }
        )
    save(out / "fiction.csv", summary)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
