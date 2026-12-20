"""Resolve a date within an already selected source. No labels or new prompts."""

import json
import sys
from datetime import datetime
from pathlib import Path

from clauses import csv_rows
from date_links import Link, choose, observation, scores
from event_year import alternatives, consensus, inspect
from event_year_trial import walk
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional
from witness_gate import role

NAME = "temporal-date-links"
ARMS = ("single", "leftmost", "local", "disjoint")
METHODS = ("first", "qwen")


def police(notes, graph, lab):
    reports, spec = fictional(notes / "temporal-agreement")
    ref = datetime.fromisoformat(spec["reference"])
    old = notes / "temporal-event-scope"
    file = old / "local/police.csv"
    assert sha(file) == next(
        r["sha256"]
        for r in csv_rows(old / "seal.csv")
        if r["file"] == "local/police.csv"
    )
    lookup = {r["id"]: r for r in reports}
    rows = []
    for r in csv_rows(file):
        x = lookup[r["report"]]
        text = x["text"]
        key = ("fiction", int(x["id"][1:]), 0, len(text))
        why, minute = observation(
            text,
            graph[key],
            ref.hour * 60 + ref.minute,
            int(x["received"]),
            r["mode"] == "bounded",
        )
        rows.append(
            {**r, "minute": minute if minute is not None else "U", "reason": why}
        )
    assert len(rows) == 80
    save(lab / "police.csv", rows)


def run(s, notes, prior, lab):
    graph = {
        (scope, t, a, b): [Link(*x) for x in xs]
        for scope, t, a, b, xs in load(lab / "links.json")
    }
    police(notes, graph, lab)
    source = prior / "answer-decisions.csv"
    assert sha(source) == sha(notes / STUDY / source.name)
    frozen = {(x["name"], x["arm"], x["method"]): x for x in csv_rows(source)}
    checks = []
    decisions = []
    relations = []
    paths = {}
    for name, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = name.rsplit("-", 1)[0]
        variants = {}
        for method in METHODS:
            raw = frozen.pop((name, arm, method))
            pair = [int(raw[k]) for k in "ab"]
            options = []
            meta = {"name": name, "arm": arm, "method": method}
            for side, (n, target, ids) in enumerate(
                zip(pair, targets, lists, strict=True)
            ):
                assert not n or n - 1 in ids
                if not n:
                    options.append({p: (0, False) for p in ARMS})
                    continue
                x = bank[n - 1]
                if len(x["dates"]) == 1:
                    accepted = inspect(bank, n - 1, target)[0] == "accepted"
                    options.append({p: (1, accepted) for p in ARMS})
                    continue
                group = graph[scope, x["turn"], x["start"], x["end"]]
                assert len(group) == len(x["dates"])
                weights = scores(x["text"], group, target)
                j = choose(weights)
                want = role(target) if target else ""

                def eligible(r, want=want):
                    return r.kind == want and not r.risk

                ok = bool(j and eligible(group[j - 1]))
                checks.append(
                    [
                        weights,
                        j,
                        bool(j and group[j - 1].kind == want),
                        bool(j and group[j - 1].risk),
                        ok,
                    ]
                )
                for ix, (r, weight) in enumerate(zip(group, weights, strict=True), 1):
                    relations.append(
                        {
                            **meta,
                            "side": side,
                            "id": n,
                            "index": ix,
                            "kind": r.kind,
                            "phase": r.phase,
                            "risk": int(r.risk),
                            "score": weight,
                            "chosen": int(j == ix),
                        }
                    )
                options.append(
                    {
                        "single": (0, False),
                        "leftmost": (1, eligible(group[0])),
                        "local": (j, ok),
                        "disjoint": (j, ok),
                    }
                )
            for policy in ARMS:
                (a, ok1), (b, ok2) = [v[policy] for v in options]
                multi = policy == "disjoint"
                allowed = bool(a and b and (pair[0] != pair[1] or multi and a != b))
                choices = [*pair, a, b, int(multi), int(allowed)]
                stamps = [
                    bank[i - 1]["dates"][j - 1] if j else None
                    for i, j in zip(pair, [a, b], strict=True)
                ]
                key = tuple(choices[:4] + [int(allowed)])
                if key not in variants:
                    variants[key] = len(paths)
                    paths[variants[key]] = alternatives(*stamps) if allowed else []
                decisions.append(
                    (
                        {
                            **meta,
                            "policy": policy,
                            "a": pair[0],
                            "b": pair[1],
                            "i": a,
                            "j": b,
                            "allowed": int(allowed),
                        },
                        variants[key],
                        ok1 and ok2,
                        all(x and x[0] for x in stamps),
                    )
                )
    assert len(decisions) == 3200 and not frozen
    save(lab / "relations.csv", relations)
    save(lab / "picks.csv", [r for r, *_ in decisions])
    (lab / "checks.json").write_text(
        json.dumps(checks)
        + "\n"
        + json.dumps(
            [
                [
                    r["a"],
                    r["b"],
                    r["i"],
                    r["j"],
                    r["policy"] == "disjoint",
                    bool(r["allowed"]),
                ]
                for r, *_ in decisions
            ]
        )
        + "\n"
    )
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "graphs.csv",
                "links.json",
                "relations.csv",
                "picks.csv",
                "police.csv",
                "checks.json",
            )
        ],
    )
    print(len(checks), "ambiguous endpoint checks", len(decisions), "pairs", flush=True)
    write_answers(prior, lab, paths, decisions)


def write_answers(prior, lab, paths, decisions):
    values = walk(prior, lab, paths)
    results = []
    for record, k, ok, full in decisions:
        days = consensus(values[k])
        results.append(
            {
                **{key: record[key] for key in ("name", "arm", "method", "policy")},
                "checked": days if ok and full and days is not None else "U",
                "mention": days if full and days is not None else "U",
                "conditional": days if days is not None else "U",
            }
        )
    save(lab / "answers.csv", results)
    save(
        lab / "answer-seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("answers.csv", "chain.csv", "dated.csv", "arcs.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
