"""Complete only uncached cells of the two raw equivalence matrices."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from measure import save
from pair_alignment import Trace, data, examples, infer
from reader import load

STUDY = "temporal-joint-assignment"


def matrix(env, group, lines, mode, decide):
    name, q, _ = group
    trace = Trace(decide)
    for line in lines:
        for label in q["rubric"]:
            env["llm_equivalence"](
                first_paragraph=label, second_paragraph=line, llm=trace
            )
    return trace.summary(name, mode)


def live(s, old, out):
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    env, groups = data(s)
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
            path = old / (key + ".json")
            return load(path)["code"] if path.exists() else infer(client, cache, p, key)

        def compute(item):
            return matrix(env, *item, decide)

        items = [
            (group, lines, mode)
            for mode in ("raw", "other")
            for group, lines in examples(groups, {}, mode)
        ]
        rows = []
        for i, r in enumerate(pool.map(compute, items), 1):
            rows.append(r)
            if i % 20 == 0:
                print(i, r["mode"], flush=True)
        save(out / "matrices.csv", rows)


if __name__ == "__main__":
    live(*map(Path, sys.argv[1:]))
