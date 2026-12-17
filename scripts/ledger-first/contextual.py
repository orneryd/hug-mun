"""Offline pairing, causal prefix reconstruction and matched Qwen requests."""

import json
import os
import sys
from pathlib import Path

import httpx
from clauses import NOTES, csv_rows
from dual_history import history
from dual_infer import infer
from dual_support import adjacent
from measure import sha
from reader import digest, load


def lineages(stream, wanted):
    last = {}
    previous = -1
    pending = {}
    for t, pos, subject, occurred, _ in stream:
        if t != previous:
            if t <= previous:
                raise ValueError("source turn order")
            for topic, ref in pending.items():
                last[topic] = (last.get(topic, []) + [ref])[-3:]
            pending.clear()
            previous = t
        if pos in wanted:
            yield pos, subject, last.get(subject, [])
        if subject and occurred:
            pending[subject] = (t, pos)


def reconstruct(scope, items, root, oc):
    spans = adjacent(root, scope)
    wanted = {item[side]["id"] for item in items for side in ("a", "b")}
    known = {
        k: (s, trail) for k, s, trail in lineages(history(scope, root, oc), wanted)
    }
    for p in sorted(items, key=lambda p: p["a"]["seq"]):
        a, b = p["a"], p["b"]
        assert a["scope"] == b["scope"] == scope and a["turn"] == b["turn"]
        for ref in (a, b):
            span = spans[ref["id"]]
            assert (span["Quote"], span["Turn"], span["Offset"]) == (
                ref["text"],
                ref["turn"],
                ref["start"],
            )
        assert spans[a["id"]]["Next"] == b["id"] and p["id"] == digest(
            [scope, a["id"], b["id"]]
        )
        anchor = a if known[a["id"]][0] else b
        subject, trail = known[anchor["id"]]
        assert len(trail) <= 3 and all(
            t < a["turn"] and spans[k]["Turn"] == t for t, k in trail
        )
        earlier = [
            {"turn": t, "id": k, "quote": spans[k]["Quote"][:360]} for t, k in trail
        ]
        yield {
            "id": p["id"],
            "anchor": anchor["id"],
            "topic": subject,
            "scope": scope,
            "turn": a["turn"],
            "earlier": earlier,
            "current": [a["text"], b["text"]],
        }


def classify(cli, folder, x, i):
    history = [r["quote"] for r in x["earlier"]]
    result = {}
    for arm in ["alone", "context"] if i % 2 == 0 else ["context", "alone"]:
        name = x["id"] + ("-" + arm if history else "-shared")
        if not history and result:
            result[arm] = result["alone" if arm == "context" else "context"]
            continue
        result[arm] = infer(
            cli,
            folder,
            name,
            [x["current"]],
            history=history if arm == "context" else [],
        )
    return result


def run(work, root, oc, dual):
    folder = work / "votes"
    folder.mkdir(exist_ok=True)
    (work / "pairs").mkdir(exist_ok=True)
    auth = Path(os.environ["LEDGER_READER_KEY_FILE"]).read_text().strip()
    port = int(os.environ["LEDGER_READER_PORT"])
    i = 0
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        trust_env=False,
        headers={"Authorization": "Bearer " + auth},
        timeout=200,
    ) as cli:
        for meta in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
            key = meta["key"]
            assert (
                sha(root / "parsed" / (key + ".jsonl")) == meta["hash"]
                and sha(root / "inputs" / (key + ".json")) == meta["input_sha"]
            )
            items = load(dual / "pairs" / (key + ".json"))["items"]
            rows = []
            for x in reconstruct(key, items, root, oc):
                votes = classify(cli, folder, x, i)
                rows.append({**x, **votes})
                i += 1
            (work / "pairs" / (key + ".json")).write_text(
                json.dumps(rows, ensure_ascii=False)
            )
            print(key, i, sum(bool(r["earlier"]) for r in rows), flush=True)
    assert i == 699


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
