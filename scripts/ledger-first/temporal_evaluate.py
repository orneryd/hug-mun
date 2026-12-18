"""Offline coverage and local mock grading, separated from classification."""

import ast
import re
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from clauses import LIMIT, csv_rows
from clock_dates import dates
from measure import files, group_sources, save, unpack
from reader import GRADE, call, digest, load, original
from temporal_classify import client

CORRECTED = {"100K-01-1", "1M-18-2", "10M-03-2"}
SCOPES = {k.rsplit("-", 1)[0] for k in CORRECTED} | {
    f"{s}-{i:02}" for s in ("100K", "500K", "1M", "10M") for i in (2, 4)
}


def evaluate(lab, base, hybrid, overlay, arms):
    src = base / "sources"
    panels = {a: load(lab / a / "packets.json") for a in arms}
    results = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            key = f"{split}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            questions = ast.literal_eval(raw["probing_questions"])["temporal_reasoning"]
            other = load(overlay / key / "rubrics.json")["temporal_reasoning"]
            baseline = load(hybrid / "data" / key / "blind.json")
            for j, q in enumerate(questions):
                name = f"{key}-{j + 1}"
                assert (q != other[j]) == (name in CORRECTED)
                assert (
                    q["source_chat_ids"] == other[j]["source_chat_ids"]
                    and q["time_points"] == other[j]["time_points"]
                )
                groups = group_sources(q, turns)
                status = "valid"
                if not groups or any(not any(g) for g in groups):
                    status = "missing"
                elif any(len(opts) > 1 for g in groups for opts in g):
                    status = "ambiguous"
                days = {d for v in q["time_points"] for _, _, d in dates(v) if d}

                def complete(ids, groups=groups, status=status):
                    positions = {f"u{k}" for k in ids}
                    return (
                        int(
                            all(
                                any(opts and set(opts) <= positions for opts in g)
                                for g in groups
                            )
                        )
                        if status == "valid"
                        else ""
                    )

                old = baseline[18 + j]
                assert old["question"] == q["question"] == other[j]["question"]
                prior = complete(
                    map(
                        int,
                        re.findall(r"^\[Turn (\d+) ", old["evidence"], re.MULTILINE),
                    )
                )
                for arm in arms:
                    item = panels[arm].pop(name)
                    text = item["evidence"]
                    assert item["question"] == q["question"] and len(text) <= LIMIT
                    assert all(f"[Turn {t}] " in text for t in item["ids"])
                    shown = {d for _, _, d in dates(text) if d}
                    results.append(
                        {
                            "arm": arm,
                            "name": name,
                            "status": status,
                            "hybrid": prior,
                            "direct": complete(item["direct"]),
                            "no_promotion": complete(item["unpromoted"]),
                            "complete": complete(item["ids"]),
                            "union": complete(item["union"]),
                            "union_chars": item["union_chars"],
                            "union_sha": item["union_sha"],
                            "all_dates": int(days <= shown) if len(days) >= 2 else "",
                            "chars": len(text),
                        }
                    )
    assert len(results) == 200 * len(arms) and not any(panels.values())
    save(lab / "coverage.csv", results)


def pickup(lab, arms, names=None):
    panels = {a: load(lab / a / "packets.json") for a in arms}
    if names is None:
        names = [f"{scope}-{j}" for scope in sorted(SCOPES) for j in (1, 2)]
    for name in names:
        for arm in sorted(arms, key=lambda a: digest([name, a])):
            item = panels[arm][name]
            yield name, arm, {k: item[k] for k in ("question", "evidence")}


def read(lab, arms, names=None):
    folder = lab / "answers"
    folder.mkdir(exist_ok=True)
    with closing(client("reader")) as c:
        for name, arm, data in pickup(lab, arms, names):
            print(name, arm, flush=True)
            call(c, "reader", folder / (digest(data) + ".json"), original(), data)


def grade(lab, base, overlay, arms, names=None, output="grades.csv"):
    folder = lab / "grades"
    folder.mkdir(exist_ok=True)
    scores = []
    with closing(client("judge")) as c:
        for name, arm, data in pickup(lab, arms, names):
            key, j = name.rsplit("-", 1)
            src = lab / "answers" / (digest(data) + ".json")
            response = load(src)
            assert response["text"]
            record = {
                "name": name,
                "arm": arm,
                "changed_label": int(name in CORRECTED),
                "answer_hash": digest(response["text"]),
                "packet": digest(data["evidence"]),
                "finish": response["finish"],
            }
            for label, directory in [
                ("original", base / "data"),
                ("corrected", overlay),
            ]:
                q = load(directory / key / "rubrics.json")["temporal_reasoning"][
                    int(j) - 1
                ]
                assert q["question"] == data["question"]
                task = {
                    "question": q["question"],
                    "reference": q["answer"],
                    "rubric": q["rubric"],
                    "response": response["text"],
                }
                path = folder / (digest(task) + ".json")
                call(c, "judge", path, GRADE, task)
                record[label] = load(path)["credit"]
                assert record[label] is not None
            scores.append(record)
    assert len(scores) == (22 if names is None else len(names)) * len(arms)
    save(lab / output, scores)


def compare(lab, arms, baseline_arm=None):
    control = (
        "epoch" if "axes" in arms else ("milestones" if "epoch" in arms else "rules")
    )
    if "observed" in arms:
        control = "spans" if "spans" in arms else "neutral"
    if baseline_arm is not None:
        assert baseline_arm in arms
        control = baseline_arm
    output = []
    for file, fields in [
        (
            "coverage",
            ["complete", "all_dates", "hybrid", "direct", "no_promotion", "union"],
        ),
        ("grades", ["original", "corrected"]),
    ]:
        values = list(csv_rows(lab / (file + ".csv")))
        for field in fields:
            rows = {
                a: {
                    r["name"]: float(r[field])
                    for r in values
                    if r["arm"] == a and r[field] != ""
                }
                for a in arms
            }
            for arm in arms:
                reference = {
                    "union": "complete",
                    "no_promotion": "direct",
                    "direct": "hybrid",
                    "hybrid": "complete",
                }.get(field)
                if reference:
                    baseline = {
                        r["name"]: float(r[reference])
                        for r in values
                        if r["arm"] == arm and r[reference] != ""
                    }
                else:
                    baseline = rows[control]
                assert rows[arm].keys() == baseline.keys()
                diff = {k: v - baseline[k] for k, v in rows[arm].items()}
                counts = Counter(k.rsplit("-", 1)[0] for k in diff)
                pairs = np.array(
                    [
                        [
                            sum(
                                v for k, v in diff.items() if k.rsplit("-", 1)[0] == key
                            ),
                            n,
                        ]
                        for key, n in sorted(counts.items())
                    ]
                )
                draw = np.random.default_rng(20261217).integers(
                    len(pairs), size=(10000, len(pairs))
                )
                total = pairs[draw].sum(axis=1)
                lo, hi = np.quantile(total[:, 0] / total[:, 1], [0.025, 0.975])
                output.append(
                    {
                        "metric": field,
                        "baseline": reference or control + "/" + field,
                        "arm": arm,
                        "n": len(diff),
                        "total": sum(rows[arm].values()),
                        "wins": sum(x > 0 for x in diff.values()),
                        "losses": sum(x < 0 for x in diff.values()),
                        "low_pp": round(100 * lo, 2),
                        "high_pp": round(100 * hi, 2),
                    }
                )
    save(lab / "comparisons.csv", output)


if __name__ == "__main__":
    lab, base, hybrid, overlay = map(Path, sys.argv[2:6])
    arms = sys.argv[6:]
    assert arms and set(arms) <= {
        "rules",
        "qwen",
        "luna",
        "milestones",
        "epoch",
        "axes",
        "spans",
        "neutral",
        "observed",
    }
    if sys.argv[1] == "read":
        read(lab, arms)
    elif sys.argv[1] == "grade":
        grade(lab, base, overlay, arms)
    elif sys.argv[1] == "coverage":
        evaluate(lab, base, hybrid, overlay, arms)
    else:
        assert sys.argv[1] == "compare"
        compare(lab, arms)
