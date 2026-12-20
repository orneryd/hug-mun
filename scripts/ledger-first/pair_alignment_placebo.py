"""Exploratory length-matched control. The hints are deliberately wrong."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np
from identity_slots_dates import verify
from line_evidence import LIMIT, STUDY, render
from measure import save, sha
from pair_alignment import HERE, Trace, data, examples, infer, run
from reader import load
from scipy.optimize import linear_sum_assignment


def swap(views):
    slots = []
    result = {}
    for name, arms in sorted(views.items()):
        result[name] = {"placebo": list(arms["draft"])}
        for j, (line, quote) in enumerate(
            zip(arms["draft"], arms["context"], strict=True)
        ):
            if quote == line:
                continue
            pre = "Possible topic from source “"
            tail = "” — " + line
            hint = quote[len(pre) : -len(tail)]
            assert hint and render([line], hint) == [quote]
            slots.append((name, j, hint))
    cost = np.array(
        [
            [
                abs(len(x) - len(y))
                if a.rsplit("-", 1)[0] != b.rsplit("-", 1)[0] and x != y
                else np.inf
                for b, _, y in slots
            ]
            for a, _, x in slots
        ]
    )
    left, right = linear_sum_assignment(cost)
    stats = []
    for i, j in zip(left, right, strict=True):
        assert np.isfinite(cost[i, j])
        name, k, hint = slots[i]
        donor, pos, other = slots[j]
        result[name]["placebo"][k] = render([views[name]["draft"][k]], other)[0]
        stats.append(
            {
                "name": name,
                "slot": k,
                "length": len(hint),
                "donor": donor,
                "position": pos,
                "replacement": len(other),
            }
        )
    for x in result.values():
        assert len("\n".join(x["placebo"])) <= LIMIT
    return result, stats


def build(notes, lab, out):
    verify(notes, lab, "seal.csv", STUDY)
    views, stats = swap(load(lab / "views.json"))
    (out / "placebo.json").write_text(json.dumps(views))
    save(out / "donors.csv", stats)
    save(
        out / "hint-seal.csv",
        [{"file": f, "sha256": sha(out / f)} for f in ("placebo.json", "donors.csv")],
    )


def live(s, notes, out):
    verify(notes, out, "hint-seal.csv", HERE)
    env, groups = data(s)
    views = load(out / "placebo.json")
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

        def example(item):
            group, lines = item
            judge = Trace(lambda p, key: infer(client, out / "cache", p, key))
            run(env, "placebo", group, lines, judge)
            return judge.summary(group[0], "placebo")

        rows = []
        for i, row in enumerate(
            pool.map(example, examples(groups, views, "placebo")), 1
        ):
            rows.append(row)
            if i % 20 == 0:
                print(i, flush=True)
        save(out / "placebo.csv", rows)


if __name__ == "__main__":
    {"build": build, "live": live}[sys.argv[1]](*map(Path, sys.argv[2:]))
