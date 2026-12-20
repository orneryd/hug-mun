"""Reopen provisional slots inside identical contexts. Freeze before scoring."""

import sys
from pathlib import Path

from agreement_routes import possible, shortest
from clauses import csv_rows
from fact_times import evaluate, ready
from fact_times import verify as verify_times
from fact_times_graph import run as graph
from fact_times_trial import prior_verified, questions
from measure import save, sha
from parallel_search import passage
from qualified_rules import verify_gate
from qualified_trial import spans
from question_audit import proposals
from reader import digest, load
from reconsider import (
    bid,
    choose,
    describe,
    outcome,
    retain,
    strength,
    verify,
    verify_retention,
)
from reconstruct_luna import inputs
from requery import cost, index
from requery_trial import build_panel
from specialist_extract import fictional

ARMS = ("locked", "added", "open")


def requests(s, notes):
    for n, _, ws, x in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        yield n, {k: describe(ws, x[k]) for k in "ab"}


def police(s, notes, prior, out, checks, retained):
    reports, spec = fictional(notes / "temporal-agreement")
    dist = shortest(spec["minimum_minutes_undirected"])
    checked = {
        (r["report"], r["cut"]): r
        for r in csv_rows(prior / "protected/output/reports.csv")
        if r["arm"] == "event"
    }
    readings = {
        r["report"]: r["reported"]
        for r in csv_rows(notes / "temporal-actions/results/routes.csv")
        if r["arm"] == "arrival"
    }
    rows = []
    for r in reports:
        name = r["id"]
        # A raw, unchecked tag proposes a vehicle. No future anchor is visible.
        initial = possible(
            {
                "pattern": readings[name],
                "minute": 0,
                "place": "",
                "received": int(r["received"]),
            },
            spec["anchors"],
            dist,
            int(r["received"]),
            False,
        )
        old = int(initial[0][1:]) if len(initial) == 1 else 0
        for cut in ("arrival", "final"):
            ref = checked[name, cut]
            pool = [int(v[1:]) for v in ref["options"].split()]
            assert len(pool) <= 3
            # Equal-strength alternatives cannot force an assignment. The
            # independently checked pool supplies verification on both cuts.
            a = bid(name, old, False, 0, [(2, v, 1) for v in pool])
            gate = {
                "a": a,
                "b": bid(name, 0, True),
                "checked": pool[0] if len(pool) == 1 else 0,
                "verified": len(pool) == 1,
            }
            checks.append(gate)
            chosen, accepted = outcome(gate)
            if retained is not None:
                assert retain(old, chosen, accepted, retained) == chosen
            assert (f"v{accepted}" if accepted else "") == ref["answer"]
            rows.append(
                {
                    "report": name,
                    "cut": cut,
                    "before": old,
                    "chosen": chosen,
                    "answer": accepted,
                    "reason": ref["reason"],
                }
            )
            old = chosen
    save(out / "sightings.csv", rows)


def candidates(scope, arm, old, locked, table, bank, added):
    bids = {}
    for k, other in (("a", "b"), ("b", "a")):
        previous = table[k].get(old[k] // 2, (0, 0))[0]
        options = [
            (points, 2 * u, support)
            for u, (points, support) in table[k].items()
            if support
            and u not in (old[k] // 2, old[other] // 2)
            and (arm != "added" or bank[u].turn in added)
        ]
        bids[k] = bid(scope, old[k], arm == "locked" or locked[k], previous, options)
    return bids


def trial(s, notes, lab, prior, guard=False):
    retained = [] if guard else None
    if guard:
        root = notes / "temporal-reconsider/results"
        assert sha(root / "selections.csv") == next(
            r["sha256"]
            for r in csv_rows(root / "frozen.csv")
            if r["file"] == "selections.csv"
        )
        observed = {
            (r["name"], r["side"]): r
            for r in csv_rows(root / "selections.csv")
            if r["arm"] == "open"
        }
    out = lab / "output"
    stage = prior / "prior/prior/prior"
    dates = prior_verified(s, notes, stage, lab)
    initial = {r["name"]: r for r in csv_rows(stage / "output/plain.csv")}
    path = prior / "protected/output"
    for file in ("retrieval.csv", "answers.csv", "reports.csv"):
        ref = "protected" if file == "retrieval.csv" else "results"
        assert sha(path / file) == sha(notes / "temporal-requery" / ref / file)
    base = {
        r["name"]: r for r in csv_rows(path / "answers.csv") if r["arm"] == "question"
    }
    contexts = {(r["name"], r["arm"]): r for r in csv_rows(path / "retrieval.csv")}
    known = {
        key[1:]: i for i, (key, _) in enumerate(inputs(s, notes), 1) if key[0] == "beam"
    }
    asks = dict(spans(s, notes))
    typed = dict(questions(s, notes, False))
    queries = dict(requests(s, notes))
    last = None
    panels = {}
    pairs = []
    gates = []
    checks = []
    rows = []
    predictions = []
    for n, ref in base.items():
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            last = scope
        r = contexts[n, "question"]
        turns = list(map(int, r["turns"].split()))
        before = set(map(int, contexts[n, "first"]["turns"].split()))
        added = set(turns) - before
        docs = {t: passage(raw[t]) for t in turns}
        assert (
            len(docs) == len(turns) <= len(before) <= 24
            and digest(list(docs.values())) == r["context"]
        )
        assert (
            sum(cost(t, x) for t, x in docs.items())
            == int(r["chars"])
            <= int(r["budget"])
            <= 16000
        )
        bank, _ = index(scope, docs, known)
        record = initial[n]
        old = {k: int(record[k + "_slot"]) for k in "ab"}
        assert all(not u or bank[u // 2].turn == int(record[k]) for k, u in old.items())
        table = {
            k: {
                u: strength(w, scope, queries[n][k], asks[n][k])
                for u, w in bank.items()
            }
            for k in "ab"
        }
        locked = {}
        for arm in ("locked", "guard") if guard else ARMS:
            name = n + "/" + arm
            selected = record.copy()
            bids = candidates(scope, arm, old, locked, table, bank, added)
            picks = {k: choose(bids[k], bids[z]) for k, z in (("a", "b"), ("b", "a"))}
            if arm == "guard":
                for k, u in picks.items():
                    record0 = observed[n, k]
                    assert u == int(record0["uid"]) and old[k] == int(record0["old"])
                    keep = retain(
                        old[k], u, u if int(record0["verified"]) else 0, retained
                    )
                    if keep != u:
                        bids[k]["protectedChoice"] = True
                    picks[k] = keep
            assert not picks["a"] or picks["a"] != picks["b"]
            for k, u in picks.items():
                if old[k] != u:
                    selected[k] = str(bank[u // 2].turn)
                    selected[k + "_slot"] = str(u)
                    selected[k + "_usable"] = "0"
            panel, req, _, _visible = build_panel(
                name, scope, turns, bank, selected, typed[n], dates, asks[n], gates
            )
            panels[name] = panel
            pairs.append(req)
            ok = evaluate(req)
            if arm == "locked":
                assert [int(x) for x in ok[:2]] == [int(ref[k]) for k in "ab"]
                locked = {k: bool(req["revision"] or ok[i]) for i, k in enumerate("ab")}
            # Two original actions can share a date window. Neither may
            # supply a gap from that shared mention or inherit the other's check.
            shared = picks["a"] and picks["a"] // 2 == picks["b"] // 2
            if shared:
                assert picks == old and ok == [False, False, None]
            for k, z in (("a", "b"), ("b", "a")):
                u = picks[k]
                # The revision path can put endpoints into historical order.
                verified = (
                    u
                    if any(
                        ready(req[j], req["cut"]) and req[j]["slot"] == u // 2
                        for j in "ab"
                    )
                    else 0
                )
                check = {
                    "a": bids[k],
                    "b": bids[z],
                    "checked": verified,
                    "verified": bool(verified),
                }
                checks.append(check)
                assert outcome(check) == [u, verified]
                w = bank.get(u // 2)
                item = bids[k]
                rows.append(
                    {
                        "name": n,
                        "arm": arm,
                        "side": k,
                        "old": old[k],
                        "uid": u,
                        "turn": w.turn if w else 0,
                        "new_turn": int(bool(w and w.turn in added)),
                        "full_year": int(bool(w and w.src["year"])),
                        "verified": int(bool(verified)),
                        "protected": int(locked[k]),
                        "candidate": item["challenger"],
                        "incumbent": item["previous"],
                        "score": item["points"],
                        "second": item["runner"],
                    }
                )
            predictions.append(
                {"name": n, "arm": arm, "context": r["context"], "ready": sum(ok[:2])}
            )
    assert len(pairs) == (400 if guard else 600) and len(rows) == 2 * len(pairs)
    police(s, notes, prior, out, checks, retained)
    if guard:
        verify_retention(retained)
    verify(checks)
    verify_gate(gates)
    verify_times(pairs)
    answers = graph(stage / "prior/prior", lab, panels, pairs)
    for pred, gap in zip(predictions, answers, strict=True):
        pred["days"] = "" if gap is None else gap
        if pred["arm"] == "locked":
            assert str(pred["days"]) == base[pred["name"]]["days"]
    save(out / "selections.csv", rows)
    save(out / "predictions.csv", predictions)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "selections.csv",
                "predictions.csv",
                "sightings.csv",
                "vehicles.csv",
            )
        ],
    )


if __name__ == "__main__":
    assert sys.argv[5:] in ([], ["--guard"])
    trial(*map(Path, sys.argv[1:5]), guard=bool(sys.argv[5:]))
