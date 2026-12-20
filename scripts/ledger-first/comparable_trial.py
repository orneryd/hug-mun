"""Compare provisional identities in the exact prior contexts before scoring."""

import sys
from pathlib import Path

from clauses import csv_rows
from comparable import EMPTY, archive, compare, details, joint, pool, signature, verify
from comparable_reports import police
from contradiction_trial import records
from fact_times import evaluate, ready
from fact_times import verify as verify_times
from fact_times_graph import run as graph
from fact_times_trial import prior_verified, questions
from measure import save, sha
from qualified_rules import verify_gate
from qualified_trial import spans
from question_audit import proposals
from reader import digest
from requery_trial import build_panel

ARMS = ("guard", "replace", "fill", "both")


def trial(s, notes, lab, prior):
    out = lab / "output"
    stage = prior / "prior/prior/prior/prior/prior"
    dates = prior_verified(s, notes, stage, lab)
    initial = {r["name"]: r for r in csv_rows(stage / "output/plain.csv")}
    base = {
        r["name"]: r
        for r in csv_rows(prior / "output/predictions.csv")
        if r["arm"] == "guard"
    }
    fixed = {
        (r["name"], r["side"]): r
        for r in csv_rows(prior / "output/selections.csv")
        if r["arm"] == "identity"
    }
    asks = dict(spans(s, notes))
    typed = dict(questions(s, notes, False))
    raw = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    query = {}
    for n, _, ws, _ in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        code = raw["question", digest(ws)]
        query[n] = {k: signature(ws, code.get(k, {})) for k in "ab"}
    panels = {}
    pairs, leads, requests, gates, rows, preds, audit = [], [], [], [], [], [], []
    for n, scope, context, turns, bank in records(s, notes, prior / "prior"):
        assert context == base[n]["context"]
        old = {k: int(fixed[n, k]["uid"]) for k in "ab"}
        sources = {
            u: signature(w.words, raw["source", digest(w.words)].get("a", {}))
            for u, w in bank.items()
        }
        bids = []
        for k, z in (("a", "b"), ("b", "a")):
            ref = fixed[n, k]
            table = {u: compare(query[n][k], sig) for u, sig in sources.items()}
            leads.extend(table.values())
            current = table.get(old[k] // 2, EMPTY)
            proposed = table.get(int(ref["open_uid"]) // 2, EMPTY)
            audit.append(
                {
                    "name": n,
                    "side": k,
                    "old": old[k],
                    "open_old": ref["open_old"],
                    "open_uid": ref["open_uid"],
                    **details(current),
                    **{"open_" + f: v for f, v in details(proposed).items()},
                }
            )
            # Only one newly extracted action per date window. Never overwrite
            # the second action of a prior two-action reading by assumption.
            bids.append(
                {
                    "current": current,
                    "old": old[k],
                    "other": old[z],
                    "locked": bool(int(ref["locked"]) or old[k] % 2),
                    "options": [
                        [2 * u, e]
                        for u, e in table.items()
                        if e["action"] and u not in (old[k] // 2, old[z] // 2)
                    ],
                }
            )
        for arm in ARMS:
            pair = [
                bid
                | {
                    "locked": bid["locked"]
                    or bool(bid["old"] and arm not in ("replace", "both")),
                    "fill": arm in ("fill", "both"),
                }
                for bid in bids
            ]
            pairs.append(pair)
            picks = joint(pair)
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
                    assert int(fixed[n, k]["verified"]) == verified and u == old[k]
                rows.append(
                    {
                        "name": n,
                        "arm": arm,
                        "side": k,
                        "old": old[k],
                        "uid": u,
                        "turn": bank[u // 2].turn if u else 0,
                        "verified": verified,
                        "locked": int(bid["locked"]),
                        "survivors": " ".join(map(str, pool(bid))),
                    }
                )
            preds.append(
                {"name": n, "arm": arm, "context": context, "ready": sum(ok[:2])}
            )
    assert len(pairs) == 800 and len(rows) == 1600 and len(panels) == 800
    verify(pairs, leads, police(s, notes, raw, out))
    verify_gate(gates)
    verify_times(requests)
    for p, gap in zip(
        preds, graph(stage / "prior/prior", lab, panels, requests), strict=True
    ):
        p["days"] = "" if gap is None else gap
        if p["arm"] == "guard":
            assert all(str(p[k]) == base[p["name"]][k] for k in p)
    files = {"selections.csv": rows, "predictions.csv": preds, "evidence.csv": audit}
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
