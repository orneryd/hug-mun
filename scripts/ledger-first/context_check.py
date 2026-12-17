"""Independently replay context selection and audit admission before scoring."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from clauses import NOTES, csv_rows
from context_read import client
from dual_graph import decisions, gate
from dual_history import history
from dual_infer import request_payload
from dual_support import adjacent
from measure import save, sha
from reader import MODELS, digest, load


def validate(scope, root, oc, rows, pick):
    # Include the current and future reports too. Lean must remove them.
    topics = {r["topic"] for r in rows}
    by_topic = defaultdict(list)
    observed = {}
    for turn, pos, topic, happened, _ in history(scope, root, oc):
        if topic in topics:
            fact = {
                "scope": scope,
                "topic": topic,
                "id": pos,
                "turn": turn,
                "happened": happened,
            }
            observed[pos] = fact
            by_topic[topic].append(fact)
    requests = [
        {
            "anchor": observed[r["anchor"]],
            "candidates": list(reversed(by_topic[r["topic"]])) if r["topic"] else [],
        }
        for r in rows
    ]
    spans = adjacent(root, scope)
    for r, expected in zip(rows, pick(requests), strict=True):
        anchor = observed[r["anchor"]]
        assert (anchor["turn"], anchor["topic"]) == (r["turn"], r["topic"])
        assert expected == [e["id"] for e in r["earlier"]]
        assert all(
            spans[e["id"]]["Quote"][:360] == e["quote"]
            and spans[e["id"]]["Turn"] == e["turn"]
            for e in r["earlier"]
        )


def collect(work, root, oc, dual, out):
    with client() as cli:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
    previous = {p["id"]: p for p in csv_rows(NOTES / "dual" / "proposals.csv")}
    old = {p["key"]: p for p in csv_rows(NOTES / "dual" / "stores.csv")}
    ledger = []
    stores = []
    changed = {}
    with gate("context") as pick, gate() as apply:
        for meta in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
            scope = meta["key"]
            rows = load(work / "pairs" / (scope + ".json"))
            validate(scope, root, oc, rows, pick)
            original = load(dual / "pairs" / (scope + ".json"))["items"]
            by_id = {r["id"]: r for r in rows}
            data = {}
            store = {"key": scope}
            for arm in ("alone", "context"):
                folder = work / arm / "db" / "stores" / scope
                sealed = load(folder / "sealed.json")
                assert sealed["scope"] == scope and sealed["source"] == meta["hash"]
                for kind, n in [("NEXT_OCCURRED", "occur"), ("NEXT_MENTION", "talk")]:
                    assert sealed["counts"].get(kind, 0) == int(old[scope][n])
                applied = load(folder / "links.json")
                pairs = [{**p, "vote": by_id[p["id"]][arm]} for p in original]
                assert list(decisions(pairs, apply)) == applied
                data[arm] = {p["id"]: p for p in applied}
                store[arm + "_graph"] = sealed["graph"]
                store[arm + "_paths"] = sha(folder / "paths.json")
            stores.append(store)
            for x in rows:
                k = x["id"]
                batch = previous.pop(k)
                assert batch["key"] == scope
                row = {
                    "key": scope,
                    "id": k,
                    "depth": len(x["earlier"]),
                    "topic_present": int(bool(x["topic"])),
                    "prior_sha": digest([r["id"] for r in x["earlier"]]),
                    "batch": batch["vote"],
                    "batch_link": batch["linked"],
                    "rule": batch["rule"],
                }
                for arm in ("alone", "context"):
                    prop = data[arm][k]
                    assert prop["rule"] == batch["rule"] and prop["vote"] == x[arm]
                    name = k + ("-" + arm if x["earlier"] else "-shared")
                    record = load(work / "votes" / (name + ".json"))
                    quotes = (
                        [z["quote"] for z in x["earlier"]] if arm == "context" else []
                    )
                    request = request_payload(props, [x["current"]], history=quotes)
                    assert record["hash"] == digest([MODELS["reader"], request])
                    assert record["labels"] == x[arm] and record["finish"] == "stop"
                    row.update(
                        {
                            arm: x[arm],
                            arm + "_link": prop["linked"],
                            arm + "_tokens": record["usage"]["prompt_tokens"],
                            arm + "_request": record["hash"],
                        }
                    )
                if not x["earlier"]:
                    assert (
                        row["alone_request"] == row["context_request"]
                        and x["alone"] == x["context"]
                    )
                if x["alone"] != x["context"]:
                    changed[k] = [[z["quote"] for z in x["earlier"]], x["current"]]
                ledger.append(row)
            print(scope, flush=True)
    assert len(ledger) == 699 and len(stores) == 100 and not previous
    assert len(list((work / "votes").glob("*.json"))) == len(ledger) + sum(
        bool(r["depth"]) for r in ledger
    )
    save(out / "links.csv", ledger)
    save(out / "stores.csv", stores)
    sample = {k: changed[k] for k in sorted(changed)[:24]}
    (work / "blind.json").write_text(json.dumps(sample, ensure_ascii=False))


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
