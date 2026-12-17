"""Run upstream BEAM evaluator functions without importing unused embedding models."""

import ast
import hashlib
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

from api import Client
from json_repair import repair_json
from scipy.stats import kendalltau

TYPES = [
    "abstention",
    "contradiction_resolution",
    "event_ordering",
    "information_extraction",
    "instruction_following",
    "knowledge_update",
    "multi_session_reasoning",
    "preference_following",
    "summarization",
    "temporal_reasoning",
]
FILES = {
    "prompts.py": "81fe51ab2bcd7e8ad218b3a9a969a340c38d31f90ac2d93fa78a3bb890ba157b",
    "evaluation/compute_metrics.py": "e72bf25d36d521d166862063ec94f8e7875328193142d1edddb9b4677d47780d",
    "evaluation/report_results.py": "1486a44fac721717c0a9373b32f4487c277d2bf28044cf28f649a6a74e692c96",
    "evaluation/run_evaluation.py": "518894ab65860043a24259457ddf3b1ab8ae18427b6e01e5aa90cd29c4256a3b",
    "llm.py": "1ce32f8bf67935fc0fcf169963cce79b5f7ee4e63e25baf72b174c497d364c54",
}


def load(upstream):
    src = upstream / "src"
    for file, digest in FILES.items():
        if hashlib.sha256((src / file).read_bytes()).hexdigest() != digest:
            raise ValueError(file)
    metrics = src / "evaluation/compute_metrics.py"
    prompt = next(
        v
        for v in ast.parse((src / "prompts.py").read_text()).body
        if isinstance(v, ast.Assign)
        and getattr(v.targets[0], "id", "") == "unified_llm_judge_base_prompt"
    )
    names = {"evaluate_" + k for k in TYPES} | {
        "llm_equivalence",
        "align_with_llm",
        "event_ordering_score",
        "parse_json_response",
    }
    functions = [
        f
        for f in ast.parse(metrics.read_text()).body
        if isinstance(f, ast.FunctionDef) and f.name in names
    ]
    assert names == {f.name for f in functions}
    env = {
        "re": re,
        "json": json,
        "List": list,
        "Tuple": tuple,
        "kendalltau": kendalltau,
        "repair_json": repair_json,
        "unified_llm_judge_base_prompt": ast.literal_eval(prompt.value),
    }
    exec(  # noqa: S102 - only SHA-256 pinned evaluator definitions
        compile(ast.Module(body=functions, type_ignores=[]), str(metrics), "exec"), env
    )
    return env


class Judge:
    def __init__(self, client, name):
        self.client, self.name, self.calls = client, name, 0

    def invoke(self, prompt):
        rubric = isinstance(prompt, str)
        messages = [{"role": "user", "content": prompt}] if rubric else prompt
        body = {
            "model": "gpt-4.1-mini",
            "messages": messages,
            "temperature": 0,
            "store": False,
            "max_completion_tokens": 640 if rubric else 32,
        }
        self.calls += 1
        name = f"{self.name}-{self.calls:04}-" + ("rubric" if rubric else "pair")
        return SimpleNamespace(content=self.client.complete(name, body))


def grade(client, env, folder, index, cat, q, answer):
    name = f"{folder.name}-{index:02}"
    judge = Judge(client, name)
    raw = env["evaluate_" + cat](
        rubric=q["rubric"],
        llm_response=answer,
        probing_question=q["question"],
        model=judge,
    )
    target = folder / f"{index:02}.json"
    temp = target.with_suffix(".tmp")
    temp.write_text(
        json.dumps(
            {"category": cat, "index": index, "calls": judge.calls, "evaluation": raw}
        )
    )
    temp.replace(target)
    score = raw["tau_norm" if cat == "event_ordering" else "llm_judge_score"]
    if not math.isfinite(score):
        print("undefined", name, flush=True)


def tasks(folder):
    questions = json.loads((folder / "rubrics.json").read_text())
    assert set(questions) == set(TYPES)
    answers = json.loads((folder / "answers.json").read_text())
    blind = json.loads((folder / "blind.json").read_text())
    items = [(cat, q) for cat, v in questions.items() for q in v]
    assert len(answers) == len(items) == len(blind) == 20
    for i, (cat, q) in enumerate(items):
        assert q["question"] == blind[i]["question"]
        yield folder, i, cat, q, answers[i]


def run(root, upstream, workers):
    client = Client(root)
    env = load(upstream)
    pending = {}
    seen = set()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while len(seen) < 100 or pending:
            for f in sorted((root / "data").glob("*/answers.json")):
                if f.parent in seen:
                    continue
                seen.add(f.parent)
                for task in tasks(f.parent):
                    pending[pool.submit(grade, client, env, *task)] = task[0].name
            for future in list(pending):
                if future.done():
                    key = pending.pop(future)
                    try:
                        future.result()
                    except Exception as exc:
                        print(
                            key,
                            "failure",
                            type(exc).__name__,
                            str(exc)[:105],
                            flush=True,
                        )
                        if (
                            isinstance(exc, (RuntimeError,))
                            or type(exc).__name__ == "Budget"
                        ):
                            for job in pending:
                                job.cancel()
                            raise
                    if (20 * len(seen) - len(pending)) % 50 == 0:
                        print("processed", 20 * len(seen) - len(pending), flush=True)
            time.sleep(0.5)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
