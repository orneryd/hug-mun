"""Re-run the upstream dispatcher offline against recorded calls and export the official reports."""

import ast
import csv
import hashlib
import json
import math
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from answer import payload
from judge import TYPES, Judge, load, tasks
from openpyxl import load_workbook

SIZES = {"100K": 20, "500K": 35, "1M": 35, "10M": 10}


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


class Cache:
    def __init__(self, root):
        self.conn = sqlite3.connect(f"file:{root}/meter.sqlite?mode=ro", uri=True)
        self.seen = set()
        self.usage = defaultdict(Counter)
        self.entries = []

    def complete(self, name, body):
        rows = self.conn.execute(
            "SELECT hash,response,info,status,cost FROM calls WHERE name=? AND status IN ('ok','incomplete')",
            (name,),
        ).fetchall()
        assert len(rows) == 1 and name not in self.seen, name
        self.seen.add(name)
        expected, response, info, status, cost = rows[0]
        assert expected == digest(body), name
        assert status == "ok" or (name.endswith("-answer") and response.strip())
        info = json.loads(info)
        usage = info["usage"]
        model = info["model"]
        count = self.usage[model]
        count["requests"] += 1
        count["capped"] += int(status != "ok")
        i = usage.get("input_tokens", usage.get("prompt_tokens"))
        o = usage.get("output_tokens", usage.get("completion_tokens"))
        details = usage.get(
            "input_tokens_details", usage.get("prompt_tokens_details", {})
        )
        cached = details.get("cached_tokens", 0)
        writes = details.get("cache_write_tokens_details", {})
        short = writes.get("ttl_30m_tokens", 0)
        long = writes.get("ttl_12h_tokens", 0)
        fresh = i - cached - short - long
        assert min(fresh, cached, short, long) >= 0
        if name.endswith("-answer"):
            assert model.startswith("gpt-6-luna")
            estimate = (
                fresh * 0.1 + cached * 0.01 + short * 0.125 + long * 0.25 + o * 0.5
            )
        else:
            assert model.startswith("gpt-4.1-mini")
            estimate = (i - cached) * 0.4 + cached * 0.1 + o * 1.6
        count["input_tokens"] += i
        count["output_tokens"] += o
        count["conservative_usd"] += cost / 1e6
        count["estimated_usd"] += estimate / 1e6
        self.entries.append(
            (
                name,
                expected,
                hashlib.sha256(response.encode()).hexdigest(),
                i,
                o,
                status,
            )
        )
        return response


class Playback:
    def __init__(self, cache, folder):
        self.answers = []
        self.decisions = []
        for loc, index, category, question, text in tasks(folder):
            rec = json.loads((loc / f"{index:02}.json").read_text())
            assert rec["category"] == category and rec["index"] == index
            self.answers.extend([Judge(cache, f"{loc.name}-{index:02}")] * rec["calls"])
        self.i = 0

    def invoke(self, prompt):
        answer = self.answers[self.i].invoke(prompt)
        self.i += 1
        if isinstance(prompt, list):
            self.decisions.append(int("yes" in answer.content.lower()))
        return answer


def dispatcher(upstream):
    env = load(upstream)
    path = upstream / "src/evaluation/run_evaluation.py"
    needed = [
        f
        for f in ast.parse(path.read_text()).body
        if isinstance(f, ast.FunctionDef) and f.name in ("get_rubric", "run_evaluation")
    ]
    assert len(needed) == 2
    # These transformer models are not consulted by any LLM-scored path.
    env.update(initialize_models=lambda: None, print=lambda *args: None)
    exec(compile(ast.Module(body=needed, type_ignores=[]), str(path), "exec"), env)  # noqa: S102 - only SHA-256 pinned evaluator definitions
    return env["run_evaluation"]


def replay(root, upstream, folder, env, cache):
    size, cid = folder.name.split("-")
    out = root / "official" / size / str(int(cid))
    out.mkdir(parents=True, exist_ok=True)
    blind = json.loads((folder / "blind.json").read_text())
    answers = {c: [] for c in TYPES}
    records = []
    for loc, i, cat, q, answer in tasks(folder):
        stored = cache.complete(f"{loc.name}-{i:02}-answer", payload(blind[i]))
        assert stored == answer
        answers[cat].append({"question": q["question"], "llm_response": answer})
        records.append((cat, i, blind[i], cache.entries[-1]))
    assert all(len(items) == 2 for items in answers.values())
    source = out / "results.json"
    source.write_text(json.dumps(answers))
    dest = out / "evaluation-results.json"
    judge = Playback(cache, folder)
    env(str(folder / "rubrics.json"), str(source), str(dest), judge)
    assert judge.i == len(judge.answers)
    graded = json.loads(dest.read_text())
    assert list(graded) == TYPES
    rows = []
    for cat, i, item, entry in records:
        obj = graded[cat][i % 2]
        previous = json.loads((folder / f"{i:02}.json").read_text())
        assert obj == previous["evaluation"], (folder.name, i)
        score = obj["tau_norm" if cat == "event_ordering" else "llm_judge_score"]
        assert math.isfinite(score) and 0 <= score <= 1
        values = [float(v["score"]) for v in obj["llm_judge_responses"]]
        assert all(0 <= v <= 1 for v in values)
        assert math.isclose(sum(values) / len(values), obj["llm_judge_score"])
        rows.append(
            {
                "split": size,
                "conversation": int(cid),
                "category": cat,
                "question": i % 2 + 1,
                "score": score,
                "rubric_scores": " ".join(map(str, values)),
                "tau": obj.get("tau_norm", ""),
                "event_f1": obj.get("f1", ""),
                "event_precision": obj.get("precision", "")
                if cat == "event_ordering"
                else "",
                "event_recall": obj.get("recall", "")
                if cat == "event_ordering"
                else "",
                "evidence_chars": len(item["evidence"]),
                "ranks": " ".join(item["ranks"]),
                "prompt_sha": entry[1],
                "answer_sha": entry[2],
                "answer_status": entry[5],
                "judge_calls": previous["calls"],
            }
        )
    return rows


def finish(root, upstream, export):
    export.mkdir(exist_ok=True)
    cache = Cache(root)
    env = dispatcher(upstream)
    rows = []
    for size, count in SIZES.items():
        splitrows = []
        for i in range(1, count + 1):
            splitrows.extend(
                replay(root, upstream, root / "data" / f"{size}-{i:02}", env, cache)
            )
        file = export / f"{size}.xlsx"
        subprocess.run(
            [
                sys.executable,
                str(upstream / "src/evaluation/report_results.py"),
                "--evaluation_directory",
                str(root / "official" / size),
                "--row_names",
                "evaluation-results.json",
                "--output_filename",
                str(file),
            ],
            check=True,
        )
        header, values = list(
            load_workbook(file, read_only=True, data_only=True).active.values
        )
        assert list(header[1:]) == TYPES
        for cat, value in zip(TYPES, values[1:], strict=True):
            scores = [r["score"] for r in splitrows if r["category"] == cat]
            assert len(scores) == 2 * count and math.isclose(
                sum(scores) / len(scores), value, abs_tol=1e-10
            )
        print(size, len(splitrows), "checks passed", flush=True)
        rows.extend(splitrows)
    assert len(rows) == 2000
    with (export / "scores.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (root / "call-digests.csv").open("w") as f:
        csv.writer(f).writerows(cache.entries)
    counts = dict(
        cache.conn.execute("SELECT status,count(*) FROM calls GROUP BY status")
    )
    assert counts.get("ok", 0) + counts.get("incomplete", 0) == len(cache.entries)
    for metrics in cache.usage.values():
        for k in ("estimated_usd", "conservative_usd"):
            metrics[k] = round(metrics[k], 6)
    (export / "usage.json").write_text(
        json.dumps({"status": counts, "models": cache.usage}, indent=2) + "\n"
    )


if __name__ == "__main__":
    finish(*map(Path, sys.argv[1:]))
