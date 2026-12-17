"""Add one cross-report hop per direction. Never jump over intervening mentions."""

import json
import os
import shutil
import sys
from pathlib import Path

import httpx
from chain_read import MODELS, candidates, estimate, fit, load
from clauses import inference


def cross_groups(paths, groups):
    direct, _, mentions = groups
    allowed = {
        paths[k][f]
        for k in direct
        for f in ("Earlier", "Later")
        if paths[k][f] and paths[paths[k][f]]["Turn"] != paths[k]["Turn"]
    }
    return direct, [k for k in mentions if k in allowed]


def prepare(work, root):
    dest = work / "cross"
    dest.mkdir(exist_ok=True)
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
        for item in load(work / "blind.json"):
            scope, num, kind = item["name"].rsplit("-", 2)
            if kind != "seeds":
                continue
            paths = load(work / "stores" / scope / "paths.json")
            question = item["question"]

            def measure(body, text=question):
                return estimate(cli, text, body)

            groups = candidates(
                paths,
                load(root / "runs" / scope / "result.json")[int(num)]["96"],
                question,
            )
            body, chosen, sizes, n = fit(
                paths, cross_groups(paths, groups), measure, item["budget"]
            )
            assert chosen[: sizes[0]] == item["positions"]
            items.append(
                {
                    "name": f"{scope}-{num}-cross",
                    "question": question,
                    "evidence": body,
                    "positions": chosen,
                    "sizes": sizes,
                    "measured": n,
                    "budget": item["budget"],
                }
            )
            print(scope, num, n, sizes, flush=True)
    assert len(items) == 32
    path = dest / "blind.json"
    if path.exists():
        assert load(path) == items
    else:
        path.write_text(json.dumps(items, ensure_ascii=False))


def run(role, work, base):
    dest = work / "cross"
    (dest / role).mkdir(exist_ok=True)
    controls = {i["name"]: i for i in load(work / "blind.json")}
    for item in load(dest / "blind.json"):
        for arm in ("seeds", "chain"):
            key = item["name"].rsplit("-", 1)[0] + "-" + arm
            if all(item[k] == controls[key][k] for k in ("question", "evidence")):
                if (
                    role == "judge"
                    and load(dest / "reader" / (item["name"] + ".json"))["text"]
                    != load(work / "reader" / (key + ".json"))["text"]
                ):
                    continue
                output = dest / role / (item["name"] + ".json")
                if not output.exists():
                    shutil.copyfile(work / role / (key + ".json"), output)
                    print("reuse", key, flush=True)
                break
    inference(role, dest, base, expected_count=32)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(*map(Path, sys.argv[2:]))
    else:
        run(sys.argv[1], *map(Path, sys.argv[2:]))
