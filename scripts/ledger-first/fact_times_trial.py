"""Question-blind date roles and fixed-slot comparison without scoring keys."""

import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from clauses import csv_rows
from fact_times import (
    DUE,
    OCCURRED,
    REPORTED,
    ROLES,
    SCHEDULED,
    classify,
    evaluate,
    history,
    read_claim,
    supports,
    verify,
)
from fact_times_graph import run as graph
from measure import save, sha
from parallel_search import passage
from question_audit import proposals, valid
from reader import digest, load
from reconstruct_luna import inputs
from role_epochs import fixture
from stage_trial import routes


def fact(scope, slot, role, value, since):
    return {"scope": scope, "slot": slot, "role": role, "value": value, "since": since}


def bind(f, requested, ok, unique):
    return f | {"requested": requested, "supported": bool(ok), "unique": bool(unique)}


def pair(a, b, cut, duration, parents=None, revision=False):
    parent = (parents or {}).get(b["slot"], 0)
    return {
        "a": a,
        "b": b,
        "cut": cut,
        "duration": duration,
        "revision": revision,
        "parent": parent,
        "child": b["slot"] if parent else 0,
        "sameSubject": bool(parent and parent == a["slot"]),
    }


def claims_by_turn(s, notes, primary):
    by_turn = defaultdict(list)
    for i, (key, ws) in enumerate(inputs(s, notes), 1):
        if key[0] != "beam":
            continue
        _, scope, turn, _, _, month, day, year = key
        value = date(year, month, day).toordinal() if year else 0
        c = read_claim(ws, i, turn, value, primary=primary)
        if c:
            by_turn[scope, turn].append(c)
    assert i == 2015
    return by_turn


def questions(s, notes, primary):
    for n, q, words, x in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        requests = []
        for side in "ab":
            z = x[side]
            span = " ".join(words[z["lo"] - 1 : z["hi"]]) if valid(z) else ""
            requests.append(
                classify(span, z["role"], primary=primary) if span else classify("")
            )
        # Only a single scalar difference. A positive distance carries no direction.
        scalar = bool(
            re.search(r"\bhow many (?:days|weeks)\b", q, re.IGNORECASE)
            and len(
                re.findall(
                    r"\b(?:how|what|when)\s+(?:much|many|long|is|was|did)\b",
                    q,
                    re.IGNORECASE,
                )
            )
            == 1
            and re.search(r"\b(?:between|from)\b", q, re.IGNORECASE)
        )
        yield n, (requests, scalar)


def compile_panel(name, selected, claims, requests, scalar, cut, dates):
    parents = history(list(claims.values()))
    facts = {k: fact(name, k, c.role, c.value, c.turn) for k, c in claims.items()}
    bound = []
    for side, q in zip("ab", requests, strict=True):
        slot = int(selected[side + "_slot"])
        uid = slot // 2
        observed = selected[side + "_usable"] == "1"
        if uid in claims:
            candidates = [c.uid for c in claims.values() if supports(q, c)]
            f = bind(facts[uid], q.role, uid in candidates, len(candidates) == 1)
        elif observed:
            # Preserve only previously verified occurrence or decision slots.
            row = dates[slot]
            facts[uid] = fact(name, uid, row["role"], row["day"], int(selected[side]))
            f = bind(facts[uid], q.role, True, True)
        else:
            f = bind(fact(name, uid, 0, 0, int(selected[side])), q.role, False, False)
        bound.append(f)
    need = (
        any(q.revision for q in requests)
        and requests[0].role == requests[1].role
        and requests[0].role in (DUE, SCHEDULED)
    )
    if need and requests[0].revision and not requests[1].revision:
        bound.reverse()
    independent = pair(*bound, cut, scalar, revision=need)
    versioned = pair(*bound, cut, scalar, parents, need)
    return (facts, parents), independent, versioned


def prior_verified(s, notes, prior, lab):
    from binding_trial import ingest

    records = ingest(s, notes, lab, [], True)
    assert (lab / "output/vehicles.csv").read_bytes() == (
        prior / "output/vehicles.csv"
    ).read_bytes()
    return {
        k: {"role": x["fields"]["timeRole"], "day": x["ordinal"]}
        for k, x in records.items()
        if x["safe"] and x["ordinal"]
    }


def run(s, notes, lab, prior, primary=False):
    out = lab / "output"
    probe = prior / "prior/prior"
    # Isolated, synthetic snapshot and overlap checks.
    (lab / "ledgerprobe").symlink_to(probe / "ledgerprobe")
    fixture(lab)
    dates = prior_verified(s, notes, prior, lab)
    bank = claims_by_turn(s, notes, primary)
    qs = dict(questions(s, notes, primary))
    old = {r["name"]: r for r in csv_rows(prior / "output/plain.csv")}
    panels = {}
    checks = []
    metadata = []
    catalog = []
    scope = None
    for r in csv_rows(notes / "temporal-parallel/results/retrieval.csv"):
        if r["arm"] != "parallel":
            continue
        name = r["name"]
        key = name.rsplit("-", 1)[0]
        if key != scope:
            scope = key
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
        turns = list(map(int, r["turns"].split()))
        texts = {k: passage(raw[k]) for k in turns}
        assert (
            digest(list(texts.values())) == r["context"]
            and len(texts) == len(turns) <= 24
        )
        assert (
            sum(len(f"[Turn {t}] {v}\n") for t, v in texts.items())
            == int(r["chars"])
            <= 16000
        )
        claims = {c.uid: c for t in turns for c in bank[scope, t]}
        panel, no_links, with_links = compile_panel(
            name, old[name], claims, *qs[name], max(turns), dates
        )
        panels[name] = panel
        for c in claims.values():
            catalog.append(
                {
                    "name": name,
                    "uid": c.uid,
                    "turn": c.turn,
                    "role": ROLES[c.role],
                    "full": int(bool(c.value)),
                    "revision": int(c.revision),
                    "supersedes": panel[1].get(c.uid, 0),
                }
            )
        for arm, row in [("typed", no_links), ("versions", with_links)]:
            checks.append(row)
            metadata.append((name, arm))
    assert len(checks) == 400
    clocks = routes(s, notes, out)
    assert (out / "clocks.csv").read_bytes() == (
        prior / "output/clocks.csv"
    ).read_bytes()
    for clock, row in zip(clocks, csv_rows(out / "clocks.csv")[::2], strict=True):
        name = row["report"] + "-" + row["cut"]
        a = bind(
            fact(name, 1, OCCURRED, clock["observed"], clock["received"]),
            OCCURRED,
            True,
            True,
        )
        b = bind(
            fact(name, 2, REPORTED, clock["received"], clock["received"]),
            REPORTED,
            True,
            True,
        )
        panels[name] = ({1: a, 2: b}, {})
        checks.append(pair(a, b, clock["cut"], True))
        metadata.append((row["report"], row["cut"]))
    verify(checks)
    answers = graph(probe, lab, panels, checks)
    results = []
    delays = []
    for (name, arm), req, value in zip(metadata, checks, answers, strict=True):
        if arm in ("arrival", "final"):
            delays.append(
                {
                    "report": name,
                    "cut": arm,
                    "minutes": value if value is not None else "",
                }
            )
            continue
        row = {
            "name": name,
            "arm": arm,
            "scalar": int(req["duration"]),
            "revision": int(req["revision"]),
            "matched_revision": int(req["sameSubject"]),
            "days": value if value is not None else "",
        }
        for i, k in enumerate("ab"):
            f = req[k]
            # The stored left/right ordering for a revision is old then new.
            row.update(
                {
                    k + "_slot": f["slot"],
                    k + "_ask": ROLES[f["requested"]],
                    k + "_fact": ROLES[f["role"]],
                    k + "_support": int(f["supported"]),
                    k + "_unique": int(f["unique"]),
                    k + "_full": int(bool(f["value"])),
                    k + "_ready": int(evaluate(req)[i]),
                }
            )
        results.append(row)
    save(out / "claims.csv", catalog)
    save(out / "predictions.csv", results)
    save(out / "delays.csv", delays)
    save(
        out / "frozen.csv",
        [
            {"file": k, "sha256": sha(out / k)}
            for k in (
                "predictions.csv",
                "claims.csv",
                "history.csv",
                "delays.csv",
                "clocks.csv",
                "vehicles.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:5]), primary=sys.argv[5:] == ["--primary"])
