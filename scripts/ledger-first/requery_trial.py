"""Replay the first pass, search same-conversation events and freeze blind decisions."""

import sys
from datetime import date
from pathlib import Path

from clauses import csv_rows
from fact_times import evaluate, read_claim
from fact_times import verify as verify_times
from fact_times_graph import run as graph
from fact_times_trial import compile_panel, prior_verified, questions
from independent_search import terms
from measure import save, sha
from parallel_search import passage, structured
from qualified_rules import matches, verify_gate
from qualified_trial import contexts, extend, spans
from question_audit import proposals
from reader import load
from reconstruct_luna import inputs
from requery import candidates, cost, index, pack, seeds, trace, verify
from requery_reports import replay

ARMS = ("first", "question", "event")


def queries(s, notes):
    for n, _, words, x in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        yield n, {k: set(terms(structured(words, x, k, True))) for k in "ab"}


def build_panel(key, scope, turns, bank, selected, requests, dates, ask, gates):
    visible = {u: w.src for u, w in bank.items() if w.turn in turns}
    claims = {}
    for uid, src in visible.items():
        val = (
            date(src["year"], *divmod(src["day"], 100)).toordinal()
            if src["year"]
            else 0
        )
        c = read_claim(bank[uid].words, uid, src["turn"], val, primary=False)
        if c:
            claims[uid] = c
    cut = max(turns)
    panel, _, req = compile_panel(key, selected, claims, *requests, cut, dates)
    audit = extend(scope, selected, ask, panel, req, visible, (True, True), gates)
    return panel, req, audit, visible


def audit_side(visible, bank, src, scope, ask, cut):
    same = {
        uid
        for uid, w in bank.items()
        if src
        and not src["year"]
        and w.src["year"]
        and w.turn != src["turn"]
        and w.src["day"] == src["day"]
        and src["day"]
    }
    matches_here = [f for f in visible.values() if matches(f, scope, ask)]
    return len(same), len(same & visible.keys()), len(matches_here)


def run(s, notes, lab, prior, protect=False):
    out = lab / "output"
    stage = prior / "prior/prior"
    probe = stage / "prior/prior"
    dates = prior_verified(s, notes, stage, lab)
    old = {r["name"]: r for r in csv_rows(stage / "output/plain.csv")}
    baseline = {
        r["name"]: r
        for r in csv_rows(prior / "output/predictions.csv")
        if r["arm"] == "joint"
    }
    assert len(old) == len(baseline) == 200
    known = {
        (key[1:]): i
        for i, (key, _) in enumerate(inputs(s, notes), 1)
        if key[0] == "beam"
    }
    qs = dict(queries(s, notes))
    asks = dict(spans(s, notes))
    typed = dict(questions(s, notes, False))
    traces = []
    checks = []
    gates = []
    panels = {}
    requests = []
    results = []
    evidence = []
    inventory = []
    last = None
    for n, scope, before in contexts(s, notes):
        if scope != last:
            last = scope
            path = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
            docs = {t: passage(v) for t, v in load(path)}
            sizes = {t: cost(t, v) for t, v in docs.items()}
            bank, weights = index(scope, docs, known)
            inventory.append(
                {
                    "scope": scope,
                    "turns": len(docs),
                    "windows": len(bank),
                    "sha256": sha(path),
                }
            )
        selected = old[n]
        available = {side: q for side, q in qs[n].items() if baseline[n][side] == "0"}
        anchors = seeds(before, selected, available, docs, bank, weights)
        protected = set(before[:8]) | {t for t, *_ in anchors.values()}
        protected.update(int(selected[k]) for k in "ab" if int(selected[k + "_slot"]))
        if protect:
            protected.update(w.turn for w in bank.values() if w.turn in before)
        for arm in ARMS:
            ranked = [
                candidates(scope, arm, k, anchors[k], bank, weights, before, max(docs))
                if k in anchors and arm != "first"
                else []
                for k in "ab"
            ]
            p = pack(scope, before, protected, sizes, ranked)
            checks.append(p)
            traces.append(trace(n, arm, p, docs))
            key = n + "/" + arm
            panel, req, audit, visible = build_panel(
                key, scope, p["after"], bank, selected, typed[n], dates, asks[n], gates
            )
            panels[key] = panel
            requests.append(req)
            flags = evaluate(req)
            if arm == "first":
                assert [int(v) for v in flags[:2]] == [
                    int(baseline[n][k]) for k in "ab"
                ], n
            for i, k in enumerate("ab"):
                a = audit.get(k, {})
                src = visible.get(a.get("uid"))
                total, here, match_count = audit_side(
                    visible, bank, src, scope, asks[n][k], req["cut"]
                )
                evidence.append(
                    {
                        "name": n,
                        "arm": arm,
                        "side": k,
                        "slot": a.get("uid", 0),
                        "seed": anchors[k][0] if k in anchors else 0,
                        "missing": int(bool(src and not src["year"])),
                        "same_day_index": total,
                        "same_day_kept": here,
                        "matches": match_count,
                        "witnesses": a.get("witnesses", 0),
                        "filled": a.get("filled", 0),
                        "conditional": a.get("retained", 0),
                        "ready": int(flags[i]),
                    }
                )
            results.append(
                {"name": n, "arm": arm, "a": int(flags[0]), "b": int(flags[1])}
            )
        if len(traces) % 120 == 0:
            print(len(traces) // 3, "contexts processed", flush=True)
    assert len(inventory) == 100 and len(traces) == 600
    reports, choices = replay(s, notes, prior, out)
    verify(checks, reports, choices)
    verify_gate(gates)
    verify_times(requests)
    answers = graph(probe, lab, panels, requests)
    for r, value in zip(results, answers, strict=True):
        r["days"] = "" if value is None else value
        if r["arm"] == "first":
            assert str(r["days"]) == baseline[r["name"]]["days"]
    for file, rows in [
        ("retrieval", traces),
        ("endpoints", evidence),
        ("answers", results),
        ("inventory", inventory),
    ]:
        save(out / (file + ".csv"), rows)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "retrieval.csv",
                "endpoints.csv",
                "answers.csv",
                "inventory.csv",
                "reports.csv",
                "vehicles.csv",
            )
        ],
    )


if __name__ == "__main__":
    assert sys.argv[5:] in ([], ["--protect"])
    run(*map(Path, sys.argv[1:5]), protect=bool(sys.argv[5:]))
