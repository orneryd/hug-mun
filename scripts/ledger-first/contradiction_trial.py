"""Frozen context replay. No labels, annotations of outcomes or answer keys."""

import sys
from pathlib import Path

from agreement_routes import shortest
from clauses import csv_rows
from contradiction import (
    FIELD_NAMES,
    blocked,
    candidate,
    canon,
    endpoint,
    field,
    inspect,
    joint,
    pool,
    survivors,
    verify,
)
from fact_times import evaluate, ready
from fact_times import verify as verify_times
from fact_times_graph import run as graph
from fact_times_trial import prior_verified, questions
from measure import save, sha
from parallel_search import passage
from qualified_rules import verify_gate
from qualified_trial import spans
from question_audit import proposals, valid
from reader import digest, load
from reconsider import describe
from reconstruct_luna import inputs
from requery import cost, index
from requery_reports import times
from requery_trial import build_panel
from specialist_extract import fictional

STRICT = ("object", "serial", "place", "order", "day", "year")
ARMS = {
    "guard": (),
    "identity": STRICT,
    "role": STRICT + ("role",),
    "names": FIELD_NAMES,
}


def police(s, notes, prior, out):
    reports, spec = fictional(notes / "temporal-agreement")
    raw = {
        r["id"]: r
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    tags = {
        (r["report"], r["arm"]): r
        for r in csv_rows(notes / "temporal-actions/results/routes.csv")
    }
    old = {
        (r["report"], r["cut"]): r
        for r in csv_rows(prior / "guarded/output/sightings.csv")
    }
    anchors = spec["anchors"]
    dist = shortest(spec["minimum_minutes_undirected"])
    last = max([a[-1] for a in anchors] + [int(r["received"]) for r in reports])
    groups = []
    rows = []
    for r in reports:
        key = r["id"]
        obs = raw[key].copy()
        obs.update(minute=int(obs["minute"]), received=int(obs["received"]))
        assert obs["received"] == int(r["received"])
        for label, cut in [("arrival", obs["received"]), ("final", last)]:
            known = {}
            for v, tag, _, _, received in anchors:
                if received <= cut:
                    assert known.setdefault(v, tag) == tag
            assert 0 < len(known) <= 3
            for arm in ("plate", "travel", "checked", "raw"):
                pattern = tags[key, label]["reported" if arm == "raw" else "checked"]
                missing = arm != "plate" and (obs["minute"] < 0 or not obs["place"])
                group = []
                for v, tag in sorted(known.items()):
                    checks = []
                    if arm != "travel":
                        checks = [
                            field(None if c == "?" else c, t)
                            for c, t in zip(pattern, tag, strict=True)
                        ]
                    if arm != "plate":
                        checks.append(
                            field(
                                1,
                                0
                                if missing
                                else 1
                                if times(obs, v, cut, anchors, dist)
                                else 2,
                            )
                        )
                    group.append(
                        {"uid": int(v[1:]), "supported": True, "fields": checks}
                    )
                groups.append(group)
                ids = survivors(group)
                reason = (
                    "unknown"
                    if missing
                    else "conflict"
                    if not ids
                    else "ambiguous"
                    if len(ids) > 1
                    else "accepted"
                )
                answer = ids[0] if reason == "accepted" else 0
                if arm == "checked":
                    ref = old[key, label]
                    assert (answer, reason) == (int(ref["answer"]), ref["reason"])
                rows.append(
                    {
                        "report": key,
                        "cut": label,
                        "arm": arm,
                        "options": " ".join(map(str, ids)),
                        "reason": reason,
                        "answer": answer,
                    }
                )
    assert len(rows) == 160
    save(out / "sightings.csv", rows)
    return groups


def records(s, notes, prior):
    known = {
        key[1:]: i for i, (key, _) in enumerate(inputs(s, notes), 1) if key[0] == "beam"
    }
    last = None
    for r in csv_rows(prior / "prior/protected/output/retrieval.csv"):
        if r["arm"] != "question":
            continue
        n = r["name"]
        scope = n.rsplit("-", 1)[0]
        if last != scope:
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            last = scope
        turns = list(map(int, r["turns"].split()))
        docs = {t: passage(raw[t]) for t in turns}
        assert (
            len(docs) == len(turns) <= 24
            and digest(list(docs.values())) == r["context"]
        )
        assert (
            sum(cost(t, x) for t, x in docs.items())
            == int(r["chars"])
            <= int(r["budget"])
            <= 16000
        )
        bank, _ = index(scope, docs, known)
        yield n, scope, r["context"], turns, bank


def readings(s, notes, typed, asks):
    for n, _, ws, x in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        q = {}
        for i, k in enumerate("ab"):
            z = x[k]
            words = ws[z["lo"] - 1 : z["hi"]] if valid(z) else []
            verb = canon(ws[z["action"] - 1]) if words and z["action"] else ""
            reading = describe(ws, z)
            role = typed[n][0][i].role or (reading[0]["kind"] if reading else 0)
            q[k] = endpoint(words, verb, role, reading, asks[n][k])
        yield n, q


def trial(s, notes, lab, prior):
    out = lab / "output"
    stage = prior / "prior/prior/prior/prior"
    dates = prior_verified(s, notes, stage, lab)
    initial = {r["name"]: r for r in csv_rows(stage / "output/plain.csv")}

    def choices(folder, arm):
        return {
            (r["name"], r["side"]): r
            for r in csv_rows(folder / "output/selections.csv")
            if r["arm"] == arm
        }

    fixed = choices(prior / "guarded", "guard")
    opened = choices(prior, "open")
    base = {
        r["name"]: r
        for r in csv_rows(prior / "guarded/output/predictions.csv")
        if r["arm"] == "guard"
    }
    asks = dict(spans(s, notes))
    typed = dict(questions(s, notes, False))
    queries = dict(readings(s, notes, typed, asks))
    panels = {}
    checks, requests, gates, rows, preds = [], [], [], [], []
    for n, scope, context, turns, bank in records(s, notes, prior):
        assert context == base[n]["context"]
        old = {k: int(fixed[n, k]["uid"]) for k in "ab"}
        table = {
            k: {u: inspect(w, scope, queries[n][k]) for u, w in bank.items()}
            for k in "ab"
        }
        for arm, keys in ARMS.items():
            pair = []
            for k, z in (("a", "b"), ("b", "a")):
                ref = fixed[n, k]
                current = old[k]
                lock = arm == "guard" or bool(
                    int(ref["protected"]) or int(ref["verified"])
                )
                incumbent = (
                    candidate(current, *table[k][current // 2], keys)
                    if current
                    else candidate(0, {}, False, ())
                )
                options = [
                    candidate(2 * u, sig, yes, keys)
                    for u, (sig, yes) in sorted(table[k].items())
                    if yes and u not in (current // 2, old[z] // 2)
                ]
                pair.append(
                    {
                        "old": incumbent,
                        "other": old[z],
                        "locked": lock,
                        "candidates": options,
                    }
                )
            checks.append(pair)
            picks = joint(*pair)
            selected = initial[n].copy()
            for k, u in zip("ab", picks, strict=True):
                if u != int(selected[k + "_slot"]):
                    selected[k] = str(bank[u // 2].turn) if u else "0"
                    selected[k + "_slot"] = str(u)
                    selected[k + "_usable"] = "0"
            key = n + "/" + arm
            panel, req, _, _ = build_panel(
                key, scope, turns, bank, selected, typed[n], dates, asks[n], gates
            )
            panels[key] = panel
            requests.append(req)
            ok = evaluate(req)
            if picks[0] and picks[0] // 2 == picks[1] // 2:
                assert picks == list(old.values()) and ok == [False, False, None]
            for k, u, bid in zip("ab", picks, pair, strict=True):
                w = bank.get(u // 2)
                verified = int(
                    bool(
                        u
                        and any(
                            ready(req[j], req["cut"]) and req[j]["slot"] == u // 2
                            for j in "ab"
                        )
                    )
                )
                if arm == "guard":
                    assert verified == int(fixed[n, k]["verified"])

                def conflicts(uid, keys=keys, table=table, k=k):
                    return " ".join(
                        f for f in keys if uid and table[k][uid // 2][0][f] < 0
                    )

                op = opened[n, k]
                rows.append(
                    {
                        "name": n,
                        "arm": arm,
                        "side": k,
                        "old": old[k],
                        "uid": u,
                        "turn": w.turn if w else 0,
                        "verified": verified,
                        "locked": int(bid["locked"]),
                        "conflicts": conflicts(old[k]),
                        "supported": len(bid["candidates"]),
                        "vetoed": sum(map(blocked, bid["candidates"])),
                        "survivors": " ".join(map(str, pool(bid))),
                        "open_old": op["old"],
                        "open_uid": op["uid"],
                        "open_conflicts": conflicts(int(op["uid"])),
                    }
                )
            preds.append(
                {"name": n, "arm": arm, "context": context, "ready": sum(ok[:2])}
            )
    assert len(checks) == 800 and len(rows) == 1600 and len(panels) == 800
    verify(checks, police(s, notes, prior, out))
    verify_gate(gates)
    verify_times(requests)
    for p, gap in zip(
        preds, graph(stage / "prior/prior", lab, panels, requests), strict=True
    ):
        p["days"] = "" if gap is None else gap
        if p["arm"] == "guard":
            assert all(str(p[k]) == base[p["name"]][k] for k in p)
    files = {"selections.csv": rows, "predictions.csv": preds}
    for f, v in files.items():
        save(out / f, v)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (*files, "sightings.csv", "vehicles.csv")
        ],
    )


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:]))
