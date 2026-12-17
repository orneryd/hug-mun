"""Matched one-hop retrieval. Selection is blind to rubrics and source labels."""

import json
import os
import shutil
import sys
from pathlib import Path

import httpx
from chain_cross import cross_groups
from chain_read import MODELS, candidates, estimate, fit, load, ranker
from clauses import inference


def permitted(graph, direct, groups):
    allowed = set()
    for k in direct:
        for f in ("Earlier", "Later"):
            dest = graph[k][f]
            if not dest or graph[k]["Turn"] == graph[dest]["Turn"]:
                continue
            if (
                k in groups
                and dest in groups
                and groups[k][0] == groups[dest][0]
                and groups[k] != groups[dest]
            ):
                continue
            allowed.add(dest)
    return allowed


def packs(literal, prior, provisional, groups, hits, question):
    paths = provisional | prior | literal
    (direct, left), (before, right), (after, new) = [
        cross_groups(graph, candidates(graph, hits, question))
        for graph in (literal, prior, provisional)
    ]
    assert direct == before == after
    kept = permitted(literal, direct, groups)
    return paths, {
        arm: (direct, sorted(keys, key=ranker(paths, question)))
        for arm, keys in (
            ("alias", set(left) | set(right)),
            ("open", set(left) | set(new)),
            ("split", (set(left) & kept) | set(new)),
        )
    }


def inputs(scope, *roots):
    return [load(r / "stores" / scope / "paths.json") for r in roots] + [
        load(roots[-1] / "stores" / scope / "groups.json")
    ]


def prepare(work, previous, alias, root):
    auth = Path(os.environ["LEDGER_READER_KEY_FILE"]).read_text().strip()
    port = int(os.environ["LEDGER_READER_PORT"])
    items = []
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        trust_env=False,
        headers={"Authorization": "Bearer " + auth},
        timeout=120,
    ) as cli:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
        for item in load(previous / "blind.json"):
            scope, num, kind = item["name"].rsplit("-", 2)
            if kind != "seeds":
                continue
            question = item["question"]
            hits = load(root / "runs" / scope / "result.json")[int(num)]["96"]
            paths, arms = packs(*inputs(scope, previous, alias, work), hits, question)
            memo = {}

            def measure(body, text=question, cache=memo):
                if body not in cache:
                    cache[body] = estimate(cli, text, body)
                return cache[body]

            for arm in (
                ("alias", "split") if len(items) % 4 == 0 else ("split", "alias")
            ):
                body, chosen, sizes, n = fit(paths, arms[arm], measure, item["budget"])
                assert chosen[: sizes[0]] == item["positions"]
                items.append(
                    {
                        "name": f"{scope}-{num}-{arm}",
                        "question": question,
                        "evidence": body,
                        "positions": chosen,
                        "sizes": sizes,
                        "measured": n,
                        "budget": item["budget"],
                    }
                )
            print(
                scope, num, items[-1]["evidence"] != items[-2]["evidence"], flush=True
            )
    assert len(items) == 64
    path = work / "blind.json"
    if path.exists():
        assert load(path) == items
    else:
        path.write_text(json.dumps(items, ensure_ascii=False))


def run(role, work, previous, base):
    (work / role).mkdir(exist_ok=True)
    controls = {
        (i["question"], i["evidence"]): (root, i["name"])
        for root in (previous, previous / "cross")
        for i in load(root / "blind.json")
    }
    for item in load(work / "blind.json"):
        match = controls.get((item["question"], item["evidence"]))
        if not match:
            continue
        root, key = match
        name = item["name"] + ".json"
        if (
            role == "judge"
            and load(root / "reader" / (key + ".json"))["text"]
            != load(work / "reader" / name)["text"]
        ):
            continue
        if not (work / role / name).exists():
            shutil.copyfile(root / role / (key + ".json"), work / role / name)
            print("reuse", item["name"], key, flush=True)
    inference(role, work, base)


if __name__ == "__main__":
    args = map(Path, sys.argv[2:])
    if sys.argv[1] == "prepare":
        prepare(*args)
    else:
        run(sys.argv[1], *args)
