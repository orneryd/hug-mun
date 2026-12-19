"""Compare linked and report-only replacement dates without exposing scoring labels."""

import re
import sys
from pathlib import Path

from answer_gate import eligible, pool
from answer_gate import verify as answers
from answer_passages import fact
from answer_trial import stage
from clauses import csv_rows
from client import DB
from endpoint_refs import fragments
from event_evidence import resolve
from event_spelling import folded
from event_trial import reduce_pool
from group_compare import keyed
from group_dispatch import TOKENS
from measure import save, sha
from neighbor_trial import proof
from participant_roles import extract, revision
from participant_sensitivity import explicit
from participant_trial import run as prior_run
from reader import load
from revision_graph import by_identifier, setup, snapshot
from revision_rules import CHANGE, anchor, ingest, output, verify
from specialist_extract import fictional


def ledger(lab, records, checks):
    plans, changes = ingest(records)
    with DB(lab / "ledgerprobe", lab / "revision.log") as db:
        scopes = setup(db, plans, changes)
        by_identifier(db, plans, changes)
        for cut in sorted(
            {0, max(x["turn"] for x in records)} | {r["turn"] for r in changes.values()}
        ):
            all_days, visible, confirmed = snapshot(db, cut, checks)

            def expected(items, cut=cut):
                return {
                    u: (r["stamp"], scopes[r["scope"]], r["turn"])
                    for u, r in items.items()
                    if r["turn"] <= cut
                }

            assert all_days == expected(plans | changes)
            assert visible == expected(changes)
    save(
        lab / "output/revisions.csv",
        [
            {
                "uid": uid,
                "target": changes[uid]["target"],
                "year_known": int(stamp >= 10000),
                "previous": confirmed.get(uid, 0),
            }
            for uid, (stamp, _, _) in sorted(visible.items())
        ],
    )
    return {
        uid: changes[uid] | {"stamp": stamp, "parent": confirmed.get(uid)}
        for uid, (stamp, _, _) in visible.items()
    }


def extend(q, xs, changes, records, packet, side, method, offers, trace):
    facts = {f["id"]: f for f in q["facts"]}
    extras = []
    refs = fragments(packet["question"]) or ("", "")
    ref, other = refs if side == "A" else refs[::-1]
    want = explicit(ref)
    for uid in sorted(facts.keys() & changes.keys()):
        c = changes[uid]
        if facts[uid]["checked"]:
            continue
        roles = extract(c["span"])
        role_ok = not want or any((a, k) == want for a, k, _ in roles)
        attached = bool(c["parent"] and c["parent"] in facts)
        offer = {
            "requested": q["role"],
            "explicitChange": bool(re.search(rf"\b{CHANGE}\b", ref, re.IGNORECASE)),
            "anchor": anchor(c["phrase"], ref, other) and role_ok,
            "attached": attached,
            "standalone": method == "reported",
            "day": c["stamp"],
        }
        offers.append(offer)
        kind, day = output(offer)
        if trace is not None:
            trace.append(
                {
                    "uid": uid,
                    "role": q["role"],
                    "asks_change": int(offer["explicitChange"]),
                    "anchor": int(offer["anchor"]),
                    "attached": int(attached),
                    "lead": int(uid == q["lead"]),
                    "offered_role": kind,
                }
            )
        if not kind:
            continue
        # Re-run original evidence checks. The typed offer cannot assert occurrence.
        f = fact(
            records[uid] | {"window": c["span"]},
            q["conversation"],
            q["scope"],
            ref,
            packet,
            {uid: {kind}},
            requested=q["role"],
        )
        if not eligible(q, f):
            continue
        if not day:
            f["value"] = 0
        facts[uid] = f
        extras.append(
            {
                "uid": uid,
                "event": len(records) + uid,
                "role": kind,
                "stamp": c["stamp"],
                "fits": folded(ref, c["span"]),
            }
        )
    return q | {"facts": list(facts.values())}, xs + extras


def dispatch(gn, base, previous, out):
    clock = keyed(base / "police/full/output/clock.csv", "id")
    detail = []
    for r in fictional(gn)[0]:
        cue = clock[r["id"],]["cue"]
        tokens = TOKENS.findall(r["text"])
        located = bool(cue and tokens.count(cue) == 1)
        if located:
            tokens[tokens.index(cue)] = "TARGET"
        detail.append(
            {
                "report": r["id"],
                "located": int(located),
                "revision": int(located and revision(" ".join(tokens))),
            }
        )
    save(out / "police.csv", detail)
    for name in ("routes.csv", "sightings.csv", "origins.csv"):
        save(out / name, csv_rows(previous / name))


def run(base, sn, prev, gn, qi, old, pt, lab, *, observe_pool=None):
    out = lab / "output"
    records = load(base / "records.json")
    checks = []
    changes = ledger(lab, records, checks)
    index = {r["uid"]: r for r in records}
    captured = {}

    def observe(name, arm, side, current, xs):
        captured[name, arm, side] = (
            current | {"conversation": name.rsplit("-", 1)[0]},
            xs,
        )

    work = lab / "participants"
    (work / "output").mkdir(parents=True)
    (work / "ledgerprobe").symlink_to(base / "ledgerprobe")
    prior_run(base, sn, prev, gn, qi, old, work, parse=explicit, observe_pool=observe)
    previous = work / "output"
    for f in (
        "decisions.csv",
        "routes.csv",
        "participants.csv",
        "sightings.csv",
        "origins.csv",
        "links.csv",
    ):
        assert sha(previous / f) == sha(pt / "results" / f)
    assert sha(previous / "requests.csv") == sha(pt / "explicit/requests.csv")
    assert len(captured) == 1200
    links = {int(r["uid"]): int(r["event"]) for r in csv_rows(previous / "links.csv")}
    packets = load(prev / "split/packets.json")
    original = [
        r for r in csv_rows(previous / "decisions.csv") if r["method"] == "combined"
    ]
    rows = []
    trials = []
    cases = []
    offers = []
    trace = []
    for method in ("baseline", "linked", "reported"):
        for r in original:
            name, arm = r["name"], r["arm"]
            row = r | {"method": method}
            pair = {}
            for side, pos in zip("AB", ("left", "right"), strict=True):
                q, xs = captured[name, arm, side]
                if method != "baseline":
                    q, xs = extend(
                        q,
                        xs,
                        changes,
                        index,
                        packets[name],
                        side,
                        method,
                        offers,
                        trace if arm == "prior" and method == "reported" else None,
                    )
                if observe_pool is not None and method == "reported":
                    observe_pool(name, arm, side, q, xs)
                updated, _ = reduce_pool(q, xs, True, True, cases)
                row["eligible" + side] = len(pool(updated))
                row["stage" + side] = stage(updated)
                pair[pos] = updated
            trials.append(pair)
            rows.append(row)
    for row, (a, b, v) in zip(rows, answers(trials), strict=True):
        different = (
            a and b and links.get(a, len(index) + a) != links.get(b, len(index) + b)
        )
        row.update(idA=a, idB=b, elapsed=v - 1 if v and different else "")
        for s, u in zip("AB", (a, b), strict=True):
            if u in changes:
                assert row["role" + s] == "4"
                assert changes[u]["parent"] or (
                    row["stage" + s] == "partial" and not row["elapsed"]
                )
    verify(checks, offers)
    assert proof("EventEvidence", cases) == [resolve(**c) for c in cases]
    save(out / "decisions.csv", rows)
    assert csv_rows(out / "decisions.csv")[:600] == [
        r | {"method": "baseline"} for r in original
    ]
    save(out / "offers.csv", trace)
    dispatch(gn, base, previous, out)
    save(
        out / "frozen.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "decisions.csv",
                "routes.csv",
                "sightings.csv",
                "origins.csv",
                "police.csv",
                "revisions.csv",
                "offers.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
