"""Reproduce the prior split packet before adding either type of neighbor."""

import json
import os
import shutil
import sys
from pathlib import Path

import httpx
from chain_cross import cross_groups
from chain_read import MODELS, candidates, estimate, fit, load, ranker
from clauses import inference
from provisional_read import inputs, packs, permitted


def graphs(scope, chain, alias, prior, work, arms=("event", "participant")):
    base = inputs(scope, chain, alias, prior)
    extra = {arm: load(work / arm / "stores" / scope / "paths.json") for arm in arms}
    return base, extra


def compare(base, extra, hits, text):
    paths, original = packs(*base, hits, text)
    direct, control = original["split"]
    out = {"split": (direct, control)}
    for arm, graph in extra.items():
        seeds, near = cross_groups(graph, candidates(graph, hits, text))
        assert seeds == direct
        keep = permitted(graph, direct, base[-1])
        paths = graph | paths
        out[arm] = (
            direct,
            sorted(set(control) | (keep & set(near)), key=ranker(paths, text)),
        )
    return paths, out


def prepare(work, chain, alias, prior, root):
    def select(scope, hits, text):
        return compare(
            *graphs(scope, chain, alias, prior, work, ("event",)), hits, text
        )

    prepare_pairs(work, prior, root, ("split", "event"), select)


def prepare_pairs(work, prior, root, pair, select):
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
        for old in load(prior / "blind.json"):
            scope, num, kind = old["name"].rsplit("-", 2)
            if kind != pair[0]:
                continue
            text = old["question"]
            hits = load(root / "runs" / scope / "result.json")[int(num)]["96"]
            paths, arms = select(scope, hits, text)
            memo = {}

            def measure(body, cache=memo, question=text):
                if body not in cache:
                    cache[body] = estimate(cli, question, body)
                return cache[body]

            for arm in pair if len(items) % 4 == 0 else pair[::-1]:
                body, chosen, sizes, n = fit(paths, arms[arm], measure, old["budget"])
                assert chosen[: sizes[0]] == old["positions"][: old["sizes"][0]]
                case = {
                    "name": f"{scope}-{num}-{arm}",
                    "evidence": body,
                    "positions": chosen,
                    "sizes": sizes,
                    "question": text,
                    "measured": n,
                    "budget": old["budget"],
                }
                if arm == pair[0]:
                    assert case == old
                items.append(case)
            print(
                scope, num, items[-1]["evidence"] != items[-2]["evidence"], flush=True
            )
    assert len(items) == 64
    path = work / "blind.json"
    if path.exists():
        assert load(path) == items
    else:
        path.write_text(json.dumps(items, ensure_ascii=False))


def reuse(role, work, prior, base, control="split"):
    (work / role).mkdir(exist_ok=True)
    old = {i["name"]: i for i in load(prior / "blind.json")}
    for case in load(work / "blind.json"):
        name = case["name"]
        k = name.rsplit("-", 1)[0] + "-" + control
        if any(old[k][f] != case[f] for f in ("evidence", "question")):
            continue
        dest = work / role / (name + ".json")
        if role == "judge":
            assert (
                load(work / "reader" / dest.name)["text"]
                == load(prior / "reader" / (k + ".json"))["text"]
            )
        if not dest.exists():
            shutil.copyfile(prior / role / (k + ".json"), dest)
            print("reuse", name, flush=True)
    inference(role, work, base)


if __name__ == "__main__":
    args = map(Path, sys.argv[2:])
    if sys.argv[1] == "prepare":
        prepare(*args)
    else:
        reuse(sys.argv[1], *args)
