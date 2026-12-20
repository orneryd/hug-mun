"""Replay immutable event choices with independent source and question claims."""

import sys
from datetime import date
from pathlib import Path

from claim_links import check, question, valid, verify
from claim_links_graph import install_claims, sources
from claim_links_luna import read
from claim_links_reports import policy
from clauses import csv_rows
from client import DB
from comparable import archive, compare, signature, supports
from comparable_reports import police
from contradiction_trial import records
from fact_times import evaluate, ready
from fact_times import verify as verify_time
from fact_times_graph import execute, install
from fact_times_trial import bind, fact, prior_verified, questions
from measure import save, sha
from qualified_rules import verify_gate
from qualified_trial import spans
from question_audit import proposals
from reader import digest
from requery_trial import build_panel

ARMS = ("prior", "source", "question", "both")


def query_roles(s, notes, prior, raw):
    for n, _, words, _ in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        key = ("question", digest(words))
        q = {}
        for k in "ab":
            item = signature(words, prior[key].get(k, {}))
            q[k] = (item, question(words, raw[key].get(k), item["action"]))
        yield n, q


def run(s, notes, lab, prior, *, experiment=None, narrow=None):
    out = lab / "output"
    stage = prior / "prior/prior/prior/prior/prior/prior"
    dates = prior_verified(s, notes, stage, lab)
    initial = {r["name"]: r for r in csv_rows(stage / "output/plain.csv")}
    base = {
        r["name"]: r
        for r in csv_rows(prior / "output/predictions.csv")
        if r["arm"] == "both"
    }
    chosen = {
        (r["name"], r["side"]): r
        for r in csv_rows(prior / "output/selections.csv")
        if r["arm"] == "both"
    }
    typed = dict(questions(s, notes, False))
    asks = dict(spans(s, notes))
    prior_fields = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    raw = read(s, notes)
    qs = dict(query_roles(s, notes, prior_fields, raw))
    panels = {}
    rows, preds, tests, requests, gates = [], [], [], [], []
    arms = experiment.arms if experiment else ARMS
    symbols = (
        experiment.reports(s, notes, raw, out)
        if experiment
        else police(s, notes, raw, out, policy=policy)
    )
    with DB(stage / "prior/prior/ledgerprobe", lab / "facts.log") as db:
        windows = sources(s, notes)
        original = install_claims(db, windows, prior_fields, raw)
        readings = (
            experiment.install(db, windows, prior_fields, raw, original)
            if experiment
            else {arm: original for arm in arms}
        )
        for n, scope, context, turns, bank in records(s, notes, prior / "prior/prior"):
            assert context == base[n]["context"]
            selected = initial[n].copy()
            keys = {uid: digest(w.words) for uid, w in bank.items()}
            desc = {
                uid: signature(w.words, prior_fields["source", keys[uid]].get("a", {}))
                for uid, w in bank.items()
            }
            options = {}
            for k in "ab":
                r = chosen[n, k]
                if r["uid"] != selected[k + "_slot"]:
                    selected[k + "_slot"] = r["uid"]
                    selected[k + "_usable"] = "0"
                    selected[k] = r["turn"]
                options[k] = {
                    uid for uid, x in desc.items() if supports(compare(qs[n][k][0], x))
                }
            for arm in arms:
                claims = readings[arm]
                name = n + "/" + arm
                panel, req, _, _ = build_panel(
                    name, scope, turns, bank, selected, typed[n], dates, asks[n], gates
                )
                panels[name] = panel
                facts, parents = panel
                for k, z in (("a", "b"), ("b", "a")):
                    u = int(selected[k + "_slot"])
                    uid = u // 2
                    w = bank.get(uid)
                    src = w.src if w else {}
                    f = req[k]
                    old = bool(
                        uid
                        and any(
                            ready(req[j], req["cut"]) and req[j]["slot"] == uid
                            for j in "ab"
                        )
                    )
                    assert old == bool(int(chosen[n, k]["verified"]))
                    links = claims[keys[uid]] if uid else []
                    safe = bool(
                        uid
                        and u % 2 == 0
                        and uid == f["slot"]
                        and not req["revision"]
                        and uid != req[z]["slot"]
                        and uid not in parents
                        and uid not in parents.values()
                        and not src["condition"]
                    )
                    g = {
                        "prior": old,
                        "safe": safe,
                        "identity": uid in options[k],
                        "unique": len(options[k]) == 1,
                        "full": bool(src.get("year") and src["day"]),
                        "oldRole": f["role"],
                        "asked": f["requested"],
                        "proposed": qs[n][k][1],
                        "sourcePass": experiment is not None
                        or arm in ("both", "source"),
                        "questionPass": experiment is not None
                        or arm in ("both", "question"),
                        "links": links,
                    }
                    if narrow is not None:
                        g["unique"] = narrow(
                            n, k, arm, uid, g, bank, options[k], desc, claims, keys
                        )
                    tests.append(g)
                    wanted, add, accepted, _ = check(g)
                    if add:
                        val = date(src["year"], *divmod(src["day"], 100)).toordinal()
                        assert not f["value"] or f["value"] == val
                        facts[uid] = fact(name, uid, wanted, val, w.turn)
                        req[k] = bind(facts[uid], wanted, True, True)
                    assert accepted == bool(
                        uid
                        and any(
                            ready(req[j], req["cut"]) and req[j]["slot"] == uid
                            for j in "ab"
                        )
                    )
                    rows.append(
                        {
                            "name": n,
                            "side": k,
                            "arm": arm,
                            "uid": u,
                            **{
                                key: int(g[key])
                                for key in (
                                    "prior",
                                    "safe",
                                    "identity",
                                    "unique",
                                    "full",
                                    "oldRole",
                                    "asked",
                                    "proposed",
                                )
                            },
                            "wanted": wanted,
                            "claims": " ".join(str(e["claim"]) for e in links),
                            "eligible": " ".join(
                                str(e["claim"]) for e in links if valid(e)
                            ),
                            "added": int(add),
                            "verified": int(accepted),
                        }
                    )
                requests.append(req)
                preds.append(
                    {
                        "name": n,
                        "arm": arm,
                        "context": context,
                        "ready": sum(evaluate(req)[:2]),
                    }
                )
        assert len(tests) == 1600 and len(panels) == 800
        verify(tests, symbols)
        verify_gate(gates)
        verify_time(requests)
        install(db, panels)
        for p, req in zip(preds, requests, strict=True):
            value = execute(db, req)
            p["days"] = "" if value is None else value
            if p["arm"] == "prior":
                assert all(
                    str(p[k]) == base[p["name"]][k]
                    for k in ("context", "ready", "days")
                )
    save(out / "decisions.csv", rows)
    save(out / "predictions.csv", preds)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "decisions.csv",
                "predictions.csv",
                "sightings.csv",
                "vehicles.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
