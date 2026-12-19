"""Fixed-slot temporal trial. No references or answer keys in this pass."""

import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from clauses import csv_rows
from client import DB
from fact_times import OCCURRED, REPORTED, evaluate, ready, verify
from fact_times_graph import execute, install
from fact_times_trial import (
    bind,
    claims_by_turn,
    compile_panel,
    fact,
    pair,
    prior_verified,
    questions,
)
from measure import save, sha
from parallel_search import passage
from qualified_rules import decide, eligible, matches, mention, parse, verify_gate
from question_audit import proposals, valid
from reader import digest, load
from reconstruct_luna import inputs
from stage_trial import routes

ARMS = {
    "local": (False, False),
    "years": (True, False),
    "plans": (False, True),
    "joint": (True, True),
}


def spans(s, notes):
    for name, _, words, reading in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        yield (
            name,
            {
                k: parse(
                    " ".join(words[z["lo"] - 1 : z["hi"]]) if valid(z) else "", True
                )
                for k, z in reading.items()
                if k in ("a", "b")
            },
        )


def contexts(s, notes):
    last = None
    for r in csv_rows(notes / "temporal-parallel/results/retrieval.csv"):
        if r["arm"] != "parallel":
            continue
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            last = scope
        turns = list(map(int, r["turns"].split()))
        texts = {t: passage(raw[t]) for t in turns}
        assert (
            digest(list(texts.values())) == r["context"]
            and len(texts) == len(turns) <= 24
        )
        assert (
            sum(len(f"[Turn {t}] {v}\n") for t, v in texts.items())
            == int(r["chars"])
            <= 16000
        )
        yield name, scope, turns


def check_row(src, visible, cut, years, plans):
    # Only directly stated years. Resolved values never reenter this pool.
    others = {
        u: d
        for u, d in visible.items()
        if d["year"]
        and d["day"] == src["day"]
        and d["turn"] != src["turn"]
        and d["turn"] <= cut
    }
    c = {
        "source": src,
        "candidates": list(others.values()),
        "cut": cut,
        "years": years,
        "plans": plans,
    }
    donor_ids = {i for i, d in others.items() if eligible(src, d, cut)}
    y, keep, ok, count = decide(c)
    assert len(donor_ids) == count
    return c, donor_ids, y, keep, ok


def extend(scope, selected, asks, panel, req, visible, flags, gates):
    facts, parents = panel
    audit = {}
    for k in "ab":
        f = req[k]
        uid = f["slot"]
        if not uid:
            continue
        src = visible[uid]
        c, ids, y, kept, ok = check_row(src, visible, req["cut"], *flags)
        gates.append(c)
        new = 0
        if src["condition"]:
            # Never permit the previous fallback to detach the qualification.
            req[k] = bind(f, f["requested"], False, False)
        elif (
            not req["revision"]
            and not ready(f, req["cut"])
            and uid == int(selected[k + "_slot"]) // 2
            and uid not in parents
            and uid not in parents.values()
        ):
            match = {i for i, d in visible.items() if matches(d, scope, asks[k])}
            # A corroborating statement may describe this very same event.
            if ok and uid in match and match - {uid} <= ids:
                val = date(y, *divmod(src["day"], 100)).toordinal()
                facts[uid] = fact(f["scope"], uid, src["role"], val, src["turn"])
                req[k] = bind(facts[uid], asks[k][0], True, True)
                new = 1
        audit[k] = {
            "uid": uid,
            "stated": int(bool(src["year"])),
            "same_day": len(c["candidates"]),
            "keyed": int(bool(src["event"])),
            "witnesses": len(ids),
            "filled": int(bool(y and not src["year"])),
            "conditional": int(bool(src["condition"])),
            "retained": int(kept),
            "linked": int(kept and matches(src, scope, asks[k])),
            "bound": new,
        }
    return audit


def evidence(db, rows):
    for rel in ("CONDITIONAL_SCHEDULE", "CORROBORATED_BY"):
        edges = [r for r in rows if r["rel"] == rel]
        if edges:
            db.run(
                f"""UNWIND $rows AS r CREATE (:Mention {{uid:r.uid,day:r.day,year:r.year}})
              -[:{rel}]->(:Basis {{source:r.source,qualification:r.qualification}})""",
                {"rows": edges},
            )
        got = db.run(
            f"MATCH (m:Mention)-[:{rel}]->(b:Basis) RETURN m.uid,m.day,m.year,b.source,b.qualification"
        )
        assert sorted(got) == sorted(
            [
                [r[k] for k in ("uid", "day", "year", "source", "qualification")]
                for r in edges
            ]
        )
    print(len(rows), "evidence edges read back", flush=True)


def run(s, notes, lab, prior):
    out = lab / "output"
    stages = prior / "prior"
    probe = stages / "prior/prior"
    dates = prior_verified(s, notes, stages, lab)
    qs = dict(questions(s, notes, False))
    asks = dict(spans(s, notes))
    bank = claims_by_turn(s, notes, False)
    source = defaultdict(dict)
    fiction = {}
    for i, (key, ws) in enumerate(inputs(s, notes), 1):
        if key[0] == "beam":
            _, scope, t, _, _, m, d, y = key
            source[scope, t][i] = mention(scope, t, m, d, y, ws)
        if key[0] == "fiction":
            fiction[key[1]] = ws
    fixed = {r["name"]: r for r in csv_rows(stages / "output/plain.csv")}
    base = {
        r["name"]: r
        for r in csv_rows(prior / "amended/output/predictions.csv")
        if r["arm"] == "versions"
    }
    assert len(fixed) == len(base) == 200 and len(fiction) == 20
    panels = {}
    requests = []
    meta = []
    gates = []
    details = []
    edges = []
    plans = []
    for name, scope, turns in contexts(s, notes):
        visible = {u: f for t in turns for u, f in source[scope, t].items()}
        claims = {c.uid: c for t in turns for c in bank[scope, t]}
        cut = max(turns)
        for u, f in visible.items():
            c, ids, y, keep, _ = check_row(f, visible, cut, True, True)
            gates.append(c)
            if keep:
                edges.append(
                    {
                        "uid": f"{name}/{u}",
                        "day": f["day"],
                        "year": y,
                        "source": u,
                        "qualification": f["condition"],
                        "rel": "CONDITIONAL_SCHEDULE",
                    }
                )
                plans.append(
                    {
                        "name": name,
                        "uid": u,
                        "full": int(bool(y)),
                        "selected": int(
                            any(int(fixed[name][k + "_slot"]) // 2 == u for k in "ab")
                        ),
                    }
                )
            if y and not f["year"]:
                for j in sorted(ids):
                    edges.append(
                        {
                            "uid": f"{name}/{u}",
                            "day": f["day"],
                            "year": y,
                            "source": j,
                            "qualification": "",
                            "rel": "CORROBORATED_BY",
                        }
                    )
        for arm in ("baseline", *ARMS):
            key = name + "/" + arm
            panel, _, req = compile_panel(
                key, fixed[name], claims, *qs[name], cut, dates
            )
            if arm != "baseline":
                audit = extend(
                    scope,
                    fixed[name],
                    asks[name],
                    panel,
                    req,
                    visible,
                    ARMS[arm],
                    gates,
                )
                if arm == "joint":
                    details.extend(
                        dict(name=name, side=k, **v) for k, v in audit.items()
                    )
            else:
                old = base[name]
                for k in "ab":
                    assert req[k]["slot"] == int(old[k + "_slot"])
                    assert ready(req[k], cut) == bool(int(old[k + "_ready"]))
            panels[key] = panel
            requests.append(req)
            meta.append((name, arm))
    clocks = routes(s, notes, out)
    assert (out / "clocks.csv").read_bytes() == (
        stages / "output/clocks.csv"
    ).read_bytes()
    reports = {
        r["id"]: int(r["received"]) + 1
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    # The masked targets in these reports are minutes. No month or day is given.
    sightings = {
        i: mention("fiction", reports[i], 0, 0, 0, ws) for i, ws in fiction.items()
    }
    calendar = []
    for clock, row in zip(clocks, csv_rows(out / "clocks.csv")[::2], strict=True):
        report = row["report"]
        name = report + "-" + row["cut"]
        for arm, flags in ARMS.items():
            c, _, year, keep, ok = check_row(
                sightings[report], sightings, clock["cut"], *flags
            )
            gates.append(c)
            assert not (year or keep or ok)
        calendar.append(
            {"report": report, "cut": row["cut"], "year": year, "plan": int(keep)}
        )
        a, b = [
            bind(fact(name, i, kind, clock[field], clock["received"]), kind, True, True)
            for i, kind, field in [(1, OCCURRED, "observed"), (2, REPORTED, "received")]
        ]
        panels[name] = ({1: a, 2: b}, {})
        requests.append(pair(a, b, clock["cut"], True))
        meta.append((report, row["cut"]))
    assert len(requests) == 1040
    verify_gate(gates)
    verify(requests)
    with DB(probe / "ledgerprobe", lab / "facts.log") as db:
        evidence(db, edges)
        install(db, panels)
        answers = [execute(db, r) for r in requests]
    preds = []
    delays = []
    for (name, arm), req, value in zip(meta, requests, answers, strict=True):
        result = "" if value is None else value
        if arm in ("arrival", "final"):
            delays.append({"report": name, "cut": arm, "minutes": result})
            continue
        if arm == "baseline":
            assert str(result) == base[name]["days"]
        a, b, _ = evaluate(req)
        preds.append(
            {"name": name, "arm": arm, "a": int(a), "b": int(b), "days": result}
        )
    for path, rows in [
        ("predictions", preds),
        ("audit", details),
        ("plans", plans),
        ("calendar_reports", calendar),
        ("delays", delays),
    ]:
        save(out / (path + ".csv"), rows)
    for f in ("clocks", "delays", "vehicles"):
        assert (out / (f + ".csv")).read_bytes() == (
            prior / "amended/output" / (f + ".csv")
        ).read_bytes()
    save(
        out / "frozen.csv",
        [
            {"file": f.name, "sha256": sha(f)}
            for f in sorted(out.glob("*.csv"))
            if f.stem
            in {
                "predictions",
                "audit",
                "plans",
                "calendar_reports",
                "delays",
                "clocks",
                "vehicles",
            }
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
