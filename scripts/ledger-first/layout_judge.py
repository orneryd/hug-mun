"""Run the pinned BEAM evaluator via local Gemma only, after committing answers."""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

import httpx

from layout_call import JUDGE, invoke, lock, selected, server
from layout_reader import EDITED, SEED, STUDY
from measure import save, sha
from reader import digest, load

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
import judge

SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "number", "enum": [0, 0.5, 1]},
        "reason": {"type": "string"},
    },
    "required": ["score", "reason"],
    "additionalProperties": False,
}
LOCKS = [Lock() for _ in range(256)]


def payload(prompt):
    item = isinstance(prompt, str)
    return dict(
        messages=[{"role": "user", "content": prompt}] if item else prompt,
        max_tokens=640 if item else 8,
        temperature=0,
        seed=SEED,
        chat_template_kwargs={"enable_thinking": False},
        **({"json_schema": SCHEMA} if item else {"grammar": 'root ::= ("YES" | "NO")'}),
    )


class Evaluator:
    def __init__(self, c, model, folder):
        self.c = c
        self.model = model
        self.folder = folder
        self.calls = []

    def invoke(self, prompt):
        req = payload(prompt)
        h = digest(req)
        dst = self.folder / (h + ".json")
        with LOCKS[int(h[:2], 16)]:
            if self.model is None and not dst.exists():
                raise ValueError("missing offline judgment")
            a = invoke(self.c, self.model, self.folder, h, req)
        assert a["finish"] == "stop", h
        text = a["text"].strip()
        if isinstance(prompt, str):
            parsed = json.loads(text)
            value = parsed["score"]
            assert (
                type(value) in (int, float)
                and value in (0, 0.5, 1)
                and parsed["reason"].strip()
            )
            kind = "item"
        else:
            assert text in ("YES", "NO")
            kind, value = "pair", int(text == "YES")
        self.calls.append(
            {"request": h, "sha256": sha(dst), "kind": kind, "value": value}
        )
        return SimpleNamespace(content=text)


def rubrics(root, scope):
    r = load(root / scope / "rubrics.json")
    assert list(r) == judge.TYPES
    return [(k, q) for k in r for q in r[k]]


def tasks(s, base, out, rows):
    source = s / "beam-full-2026-12-17/data"
    edits = set()
    for r in rows:
        if r["phase"] == "fiction":
            continue
        name = r["name"]
        scope, i = name.rsplit("-", 1)
        h = r["request"]
        q = json.loads(
            load(out / "requests" / (h + ".json"))["messages"][1]["content"]
        )["question"]
        a = load(out / "answers" / (h + ".json"))["text"]
        k, old = rubrics(source, scope)[int(i) - 1]
        cat, new = rubrics(base / "corrected", scope)[int(i) - 1]
        assert k == cat and q == old["question"] == new["question"]
        if old["rubric"] != new["rubric"]:
            edits.add(name)
        yield (r, cat, a, old, new)
    assert edits == set(EDITED)


def grade(s, notes, base, out, replay):
    rows = selected(notes, out)
    lock(out, rows)
    assert sha(notes / STUDY / "answers.csv") == sha(out / "answers.csv")
    env = judge.load(s / "beam-full-2026-12-17/upstream")
    folder = out / "judgments"
    folder.mkdir(exist_ok=True)
    jobs = list(tasks(s, base, out, rows))
    results = []
    calls = {}
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=360
    ) as c:
        model = None if replay else server(c, JUDGE)

        def evaluate(task):
            r, cat, a, old, new = task
            values = []
            for version, q in (("original", old), ("corrected", new)):
                llm = Evaluator(c, model, folder)
                raw = env["evaluate_" + cat](
                    rubric=q["rubric"],
                    llm_response=a,
                    probing_question=q["question"],
                    model=llm,
                )
                score = raw[
                    "tau_norm" if cat == "event_ordering" else "llm_judge_score"
                ]
                assert len(raw["llm_judge_responses"]) == len(q["rubric"])
                values.append(
                    (
                        {
                            "name": r["name"],
                            "phase": r["phase"],
                            "arm": r["arm"],
                            "version": version,
                            "category": cat,
                            "score": score if math.isfinite(score) else "undefined",
                            "item_mean": raw["llm_judge_score"],
                            "items": len(q["rubric"]),
                            "recall": raw.get("recall", ""),
                            "calls": len(llm.calls),
                            "trace": digest(llm.calls),
                        },
                        llm.calls,
                    )
                )
            print(r["name"], r["arm"], len(values[0][1]), flush=True)
            return values

        with ThreadPoolExecutor(max_workers=4) as pool:
            for values in pool.map(evaluate, jobs):
                for result, trace in values:
                    results.append(result)
                    for v in trace:
                        calls[v["request"]] = v
    save(out / "grades.csv", results)
    save(out / "judgments.csv", list(calls.values()))
    print(len(results), len(calls))


if __name__ == "__main__":
    assert sys.argv[1] in ("grade", "replay")
    grade(*map(Path, sys.argv[2:]), sys.argv[1] == "replay")
