"""Replay immutable votes into the Lean gate and an isolated NornicDB projection."""

import json
import sys
from pathlib import Path

from dual_graph import gate
from measure import save
from reader import digest, load
from resolve_questions import execute, plan
from semantic_gate import request
from semantic_infer import replay


def project(work, scope, items, apply, task, records):
    checks = [request(*item) for item in items]
    verdicts = apply(checks)
    entities = {}
    claims = []
    for (obs, attr, menu, _, vote), q, (kind, attached) in zip(
        items, checks, verdicts, strict=True
    ):
        current = obs["source"]
        turn = obs["turn"]
        offset = int(current.split(".")[1])
        entities[current] = []
        raw, choice = vote
        assert kind == (
            raw
            if q["numeric"]
            and obs["anchored"]
            and raw not in "WX"
            and not (raw == "E" and q["veto"])
            else "X"
        )
        assert attached == bool(
            choice in menu
            and q["numeric"]
            and obs["anchored"]
            and q["witness"]
            and not q["separate"]
            and all(p["anchored"] for p in menu[choice])
        )

        def add(key, payload, source=current, t=turn, pos=offset):
            claims.append(
                {
                    "key": key,
                    "turn": t,
                    "pos": pos,
                    "source": source,
                    "kind": "report",
                    "val": payload,
                }
            )

        add(current, kind)
        for letter, g in menu.items():
            latest = g[-1]
            assert latest["scope"] == scope and latest["turn"] < turn
            prev = latest["source"]
            entities[prev] = []
            add(prev, "linked" if attached and letter == choice else "proposal")
        records.append(
            {
                "scope": scope,
                "id": digest([scope, current]),
                "options": len(menu),
                "raw": raw,
                "choice": choice,
                "role": kind,
                "selected": choice if attached else "-",
                "anchor": obs["anchored"],
                "veto": q["veto"],
                "witness": q["witness"],
                "separate": q["separate"],
                "cross_key": bool(
                    attached and menu[choice][-1]["topic"] != obs["topic"]
                ),
            }
        )
    graph = {"roles": {}, "proposals": [], "linked": []}
    if not claims:
        return graph
    got = execute(
        work,
        scope=scope,
        entities=entities,
        claims=claims,
        tasks=[task | {"keys": sorted(entities)}],
    )["Rows"][0]
    expected = [[c[k] for k in ("key", "source", "turn", "pos", "val")] for c in claims]
    # The probe sorts by report turn, position, key and source.
    assert got == sorted(expected, key=lambda r: (r[2], r[3], r[0], r[1]))
    for key, pos, t, o, val in got:
        assert pos == f"e{t}.{o}"
        if val in ("linked", "proposal"):
            graph["proposals"].append([key, pos])
            if val == "linked":
                graph["linked"].append([key, pos])
        else:
            assert key == pos and val in "EULTDAX"
            graph["roles"][pos] = val
    assert len(graph["roles"]) == len(items)
    return graph


def build(work, root, prior, out):
    target = work / "graphs"
    target.mkdir(exist_ok=True)
    records = []
    totals = []
    props = load(work / "model.json")
    with gate("questions") as translate, gate("semantics") as apply:
        task = plan(
            translate, 'When did I mention "candidate"?', {"candidate": ["candidate"]}
        )
        for scope, items, quotes in replay(work, root, prior, None, props):
            graph = project(work, scope, items, apply, task, records)
            ids = set(graph["roles"]) | {a for a, b in graph["proposals"]}
            graph["quotes"] = {k: digest(quotes[k]) for k in sorted(ids)}
            totals.append(
                {
                    "scope": scope,
                    "claims": len(items),
                    "proposals": len(graph["proposals"]),
                    "linked": len(graph["linked"]),
                    "hash": digest(graph),
                }
            )
            (target / (scope + ".json")).write_text(json.dumps(graph, sort_keys=True))
            print(scope, flush=True)
    assert len(records) == 1053 and len(totals) == 100
    save(out / "claims.csv", records)
    save(out / "projections.csv", totals)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
