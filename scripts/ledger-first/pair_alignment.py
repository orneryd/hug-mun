"""Private binary Gemma calls and compact, prompt-bound branch traces."""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import SimpleNamespace

import httpx
from identity_slots_dates import verify
from line_evidence import ARMS, LIMIT, STUDY
from measure import save
from reader import digest, load

HERE = "temporal-pair-alignment"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
from judge import load as evaluator
from judge import tasks


def data(s):
    env = evaluator(s / "beam-full-2026-12-17/upstream")
    groups = []
    for f in sorted((s / "beam-m3-2026-12-17/events/data").glob("*/answers.json")):
        for loc, i, cat, q, answer in tasks(f.parent):
            if cat == "event_ordering":
                groups.append((f"{loc.name}-{i + 1}", q, answer.split("\n")))
    assert len(groups) == 200 and sum(len(q["rubric"]) for _, q, _ in groups) == 1536
    return env, groups


def request(prompt):
    assert sum(len(m["content"]) for m in prompt) <= LIMIT
    return {
        "messages": prompt,
        "model": "gemma-ledger.gguf",
        "temperature": 0,
        "max_tokens": 8,
        "seed": 20261220,
        "chat_template_kwargs": {"enable_thinking": False},
        "grammar": 'root ::= "YES" | "NO"',
    }


def infer(client, cache, p, key):
    path = cache / (key + ".json")
    if not path.exists():
        result = client.post("/v1/chat/completions", json=p).raise_for_status().json()
        a = result["choices"][0]
        value = a["message"]["content"].strip()
        assert a["finish_reason"] == "stop" and value in ("YES", "NO")
        assert result["usage"]["total_tokens"] < 2048 and not result.get("truncated")
        with NamedTemporaryFile(dir=cache, delete=False, mode="w") as f:
            json.dump({"code": value, "tokens": result["usage"]["prompt_tokens"]}, f)
        Path(f.name).replace(path)
    return load(path)["code"]


class Trace:
    def __init__(self, decide):
        self.decide = decide
        self.keys = []
        self.bits = "b"

    def invoke(self, prompt):
        p = request(prompt)
        key = digest(p)
        code = self.decide(p, key)
        assert code in ("YES", "NO")
        self.keys.append(key)
        self.bits += "1" if code == "YES" else "0"
        return SimpleNamespace(content=code)

    def summary(self, name, mode):
        return {
            "name": name,
            "mode": mode,
            "calls": len(self.keys),
            "prompts": digest(self.keys),
            "bits": self.bits,
        }


def run(env, mode, group, lines, judge):
    _name, q, _ = group
    ref = q["rubric"]
    assert len(ref) == len(set(ref)) and lines and len("\n".join(lines)) <= LIMIT
    if mode == "other":
        first = []
        for label in ref:
            first.append(
                next(
                    (
                        j
                        for j, line in enumerate(lines, 1)
                        if env["llm_equivalence"](
                            first_paragraph=label, second_paragraph=line, llm=judge
                        )
                    ),
                    0,
                )
            )
        return first
    return env["event_ordering_score"](ref, lines, "llm", judge)


def examples(groups, views, mode):
    for i, group in enumerate(groups):
        name = group[0]
        if mode == "other":
            other, _, lines = groups[(i + 2) % len(groups)]
            assert other.rsplit("-", 1)[0] != name.rsplit("-", 1)[0]
        elif mode == "raw":
            lines = group[2]
        else:
            lines = views[name][mode]
        yield group, lines


def live(s, notes, lab, out):
    env, groups = data(s)
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    views = {}
    with (
        httpx.Client(
            base_url="http://127.0.0.1:19236", timeout=120, trust_env=False
        ) as client,
        ThreadPoolExecutor(8) as pool,
    ):
        props = client.get("/props").raise_for_status().json()
        assert (
            Path(props["model_path"]).name == "gemma-ledger.gguf"
            and "620d2225c" in props["build_info"]
        )

        def decide(p, key):
            return infer(client, cache, p, key)

        def execute(example):
            group, lines = example
            judge = Trace(decide)
            run(env, mode, group, lines, judge)
            return judge.summary(group[0], mode)

        for mode in ("raw", *ARMS, "other"):
            if mode == "draft":
                for _ in range(180):
                    if (lab / "views.json").exists() and (lab / "seal.csv").exists():
                        break
                    time.sleep(5)
                verify(notes, lab, "seal.csv", STUDY)
                views = load(lab / "views.json")
            rows = []
            for i, row in enumerate(
                pool.map(execute, examples(groups, views, mode)), 1
            ):
                rows.append(row)
                if i % 10 == 0:
                    print(
                        mode,
                        i,
                        sum(r["calls"] for r in rows),
                        time.strftime("%H:%M:%S"),
                        flush=True,
                    )
            save(out / (mode + ".csv"), rows)
        from line_evidence_pairs import requests

        probes = requests(s, lab)

        def repeat(r):
            return {"hash": r["hash"], "code": decide(r["payload"], r["hash"])}

        save(out / "probes.csv", list(pool.map(repeat, probes)))


if __name__ == "__main__":
    live(*map(Path, sys.argv[1:]))
