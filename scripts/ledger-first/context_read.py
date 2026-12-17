"""Compare fixed search expansion with alternate link sets, without reference labels."""

import json
import os
from pathlib import Path

import httpx
from chain_read import estimate, fit
from context_graph import ARMS
from dual_history import expand, prior_quotes
from dual_read import choose, inputs
from dual_support import adjacent
from reader import MODELS, load


def graph_inputs(key, root, work, dual, chain, alias, prior, frames, oc):
    source = inputs(key, dual, chain, alias, prior, frames, oc)
    base, extra, signals, graph, _ = source
    graphs = {"linked": source}
    for arm in ARMS:
        db = work / arm / "db" / "stores" / key
        other = load(db / "paths.json")
        assert other.keys() == graph.keys()
        for k, original in graph.items():
            assert {f: v for f, v in original.items() if f not in ("To", "From")} == {
                f: v for f, v in other[k].items() if f not in ("To", "From")
            }
        graphs[arm] = (base, extra, signals, other, load(db / "links.json"))
    _, older = prior_quotes(key, root, oc, base[-1])
    return graphs, older, adjacent(root, key)


def select(data, hits, question):
    graphs, older, spans = data
    result = {}
    for name, g in graphs.items():

        def follow(arms, paths, rank):
            expand(arms, paths, older, spans, rank)
            variant = {"dual": arms["linked"]}
            expand(variant, paths, older, spans, rank)
            arms["union"] = variant["history"]

        paths, arms = choose(g, hits, question, follow)
        if name == "linked":
            base = paths
            result.update({k: arms[k] for k in ("dual", "history", "near", "rule")})
        else:
            assert (
                result["dual"] == arms["dual"] and result["history"] == arms["history"]
            )
        result[name] = arms["linked"]
        result[name + "_history"] = arms["union"]
    return base, result


def client():
    key = Path(os.environ["LEDGER_READER_KEY_FILE"]).read_text().strip()
    port = int(os.environ["LEDGER_READER_PORT"])
    return httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        trust_env=False,
        headers={"Authorization": "Bearer " + key},
        timeout=180,
    )


def capped(
    work,
    root,
    dual,
    chain,
    alias,
    prior,
    frames,
    oc,
    *,
    load_graph=graph_inputs,
    select_arms=select,
):
    cases = [
        r for r in load(dual / "dual" / "blind.json") if r["name"].endswith("-dual")
    ]
    cache = {}
    result = []
    with client() as cli:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
        for c in cases:
            key, i, _ = c["name"].rsplit("-", 2)
            if key not in cache:
                cache[key] = load_graph(
                    key, root, work, dual, chain, alias, prior, frames, oc
                )
            hits = load(root / "runs" / key / "result.json")[int(i)]["96"]
            question = c["question"]
            paths, arms = select_arms(cache[key], hits, question)
            memo = {c["evidence"]: c["measured"]}

            def measure(text, q=question, sizes=memo):
                if text not in sizes:
                    sizes[text] = estimate(cli, q, text)
                return sizes[text]

            fitted = {}
            for arm, groups in arms.items():
                signature = tuple(tuple(items) for items in groups)
                if signature not in fitted:
                    fitted[signature] = fit(paths, groups, measure, c["budget"])
                evidence, positions, sizes, used = fitted[signature]
                assert (
                    used <= c["budget"]
                    and positions[: sizes[0]] == c["positions"][: c["sizes"][0]]
                )
                if arm == "dual":
                    assert evidence == c["evidence"] and positions == c["positions"]
                result.append(
                    {
                        "key": key,
                        "index": int(i),
                        "arm": arm,
                        "positions": positions,
                        "tokens": used,
                        "cap": c["budget"],
                    }
                )
            print(c["name"], flush=True)
    assert len(cases) == 32 and len(result) == 32 * len(arms)
    (work / "packets.json").write_text(json.dumps(result))
