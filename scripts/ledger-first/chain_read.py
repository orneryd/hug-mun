"""Compact report-order reader, with or without one-hop traversal. No gold inputs."""

import json
import os
import sys
from pathlib import Path

import httpx
from chain_ingest import key
from clauses import CHANGE, LIMIT, NOTES, csv_rows, tokens
from reader import MODELS, digest, load, original

HEADER = "User reports in turn order. Each line starts with [Turn n]. … marks a gap within a report.\n"


def ranker(paths, question):
    words = tokens(question)

    def priority(i):
        r = paths[i]
        q = r["Quote"]
        return (
            -len(words & tokens(q)),
            -int(any(c.isdigit() for c in q) or CHANGE.search(q) is not None),
            r["Turn"],
            r["Offset"],
        )

    return priority


def candidates(paths, rows, question):
    priority = ranker(paths, question)
    direct = {key(r[0], r[1]) for r in rows}

    def add(fields):
        return {paths[k][f] for k in direct for f in fields if paths[k][f]}

    near = add(("Previous", "Next")) - direct
    thread = add(("Earlier", "Later")) - direct - near
    return tuple(sorted(group, key=priority) for group in (direct, near, thread))


def render(paths, keys):
    prev = None
    parts = [HEADER]
    for rec in sorted((paths[k] for k in keys), key=lambda r: (r["Turn"], r["Offset"])):
        if prev is None or prev["Turn"] != rec["Turn"]:
            prefix = ("\n" if prev is not None else "") + f"[Turn {rec['Turn']}] "
        else:
            prefix = " " if prev["Next"] == rec["ID"] else " … "
        parts.append(prefix + rec["Quote"])
        prev = rec
    return "".join(parts)


def fit(paths, groups, measure, budget):
    # Commit each higher-priority prefix before expanding. Never clip a quote.
    chosen = []
    sizes = []
    memo = {}

    def valid(keys):
        body = render(paths, keys)
        if len(body) > LIMIT:
            return False
        if body not in memo:
            memo[body] = measure(body)
        return memo[body] <= budget

    if not valid([]):
        raise ValueError("budget below prompt overhead")
    for group in groups:
        lo, hi = 0, len(group)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if valid(chosen + group[:mid]):
                lo = mid
            else:
                hi = mid - 1
        sizes.append(lo)
        chosen.extend(group[:lo])
        if lo < len(group):
            sizes.extend([0] * (len(groups) - len(sizes)))
            break
    body = render(paths, chosen)
    return body, chosen, sizes, memo[body]


def estimate(cli, question, ev):
    data = {"evidence": ev, "question": question}
    req = {
        "messages": [
            {"role": "system", "content": original()},
            {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
        ],
        "chat_template_kwargs": {"enable_thinking": False},
    }
    prompt = cli.post("/apply-template", json=req).raise_for_status().json()["prompt"]
    return len(
        cli.post(
            "/tokenize",
            json={"content": prompt, "add_special": True, "parse_special": True},
        )
        .raise_for_status()
        .json()["tokens"]
    )


def prepare(work, root, previous):
    old = {r["name"]: r for r in csv_rows(NOTES / "ledger-clauses" / "mock.csv")}
    items = [r for r in load(previous / "blind.json") if r["name"].endswith("-hybrid")]
    assert len(items) == 32
    auth = Path(os.environ["LEDGER_READER_KEY_FILE"]).read_text().strip()
    port = int(os.environ["LEDGER_READER_PORT"])
    pairs = []
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        trust_env=False,
        headers={"Authorization": "Bearer " + auth},
        timeout=120,
    ) as cli:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
        for j, item in enumerate(items):
            scope, num, _ = item["name"].rsplit("-", 2)
            stage = work / "stores" / scope
            question = item["question"]
            assert question == load(root / "questions" / (scope + ".json"))[int(num)]
            assert digest(item["evidence"]) == old[item["name"]]["evidence_sha"]
            budget = int(old[item["name"]]["input_tokens"])

            def measure(body, text=question):
                return estimate(cli, text, body)

            assert measure(item["evidence"]) == budget
            paths = load(stage / "paths.json")
            groups = candidates(
                paths,
                load(root / "runs" / scope / "result.json")[int(num)]["96"],
                question,
            )
            duo = []
            for name, subset in [("seeds", groups[:1]), ("chain", groups)]:
                body, chosen, sizes, n = fit(paths, subset, measure, budget)
                assert chosen and n <= budget and len(body) <= LIMIT
                duo.append(
                    {
                        "name": f"{scope}-{num}-{name}",
                        "question": question,
                        "evidence": body,
                        "positions": chosen,
                        "sizes": sizes,
                        "measured": n,
                        "budget": budget,
                    }
                )
            assert duo[0]["positions"] == duo[1]["positions"][: duo[1]["sizes"][0]]
            pairs.extend(duo[:: (-1 if j % 2 else 1)])
            print(
                scope,
                num,
                budget,
                duo[0]["measured"],
                duo[1]["measured"],
                duo[1]["sizes"],
                flush=True,
            )
    assert len({r["name"] for r in pairs}) == 64
    path = work / "blind.json"
    if path.exists():
        assert load(path) == pairs
    else:
        path.write_text(json.dumps(pairs, ensure_ascii=False))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
