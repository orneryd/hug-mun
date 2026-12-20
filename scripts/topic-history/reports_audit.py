"""Separate statement lineage from support for an incident."""

import re
import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from incident import invariant
from measure import save, sha
from witness import conflicts, domains, inputs, mask, vector

from threads import History


def reference(text, known, role):
    if role != "relay":
        return None
    hits = {k for k in re.findall(r"[a-zA-Z0-9_-]+", text) if k in known}
    return next(iter(hits)) if len(hits) == 1 else None


def relay(notes, base, out):
    rows = csv_rows(notes / "temporal-agreement/reports.csv")
    h = History()
    docs = []
    ids = set()
    results = []
    (out / "relay").mkdir()
    (out / "relay/probe").symlink_to(base / "graph/probe")
    with graph(out / "relay") as execute:
        for row in rows:
            k, t, cut = row["id"], row["text"], int(row["received"])
            h.ingest(k, [[0, len(t), t]])
            role = h.roles[k][0]
            prior = {d["ID"] for d in docs if d["Turn"] < cut}
            origin = reference(t, prior, role)
            shared = list(
                dict.fromkeys(b[0] for a, b, _, _ in h.links[k] if b[0] in prior)
            )
            possible = ([origin] if origin else []) + [u for u in shared if u != origin]
            docs.append({"ID": k, "Text": t, "Turn": cut, "Vector": vector(t)})
            assert sum(16 + len(d["Text"]) for d in docs) <= 16000
            links = [[k, u] for u in possible]
            res = execute(
                {
                    "Reports": docs,
                    "Query": t,
                    "Cut": cut,
                    "Links": links,
                    "Inspect": True,
                    "Vector": vector(t),
                }
            )
            assert (res.get("Live") or []) == links
            guided = res.get("Joint") or []
            plain = res.get("Flat") or []
            assert not guided or (guided[0] == k and guided[1] in possible)
            flat = next((u for u in plain if u in possible), "")
            decision = (
                origin
                if origin and origin in possible and guided
                else ("held" if role == "relay" else k)
            )
            results.append(
                {
                    "source": k,
                    "role": role,
                    "shared": " ".join(shared),
                    "origin": decision,
                    "guided": guided[1] if guided else "",
                    "flat": flat,
                }
            )
            if decision == k:
                ids.add(k)
    save(out / "provenance.csv", results)
    return ids


def study(s, notes, prior, out):
    ids = relay(notes, prior / "base", out)
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    assert ids == {r["id"] for r in items.values()}
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    vehicle = prior / "reports/vehiclesRun"
    verify(notes, vehicle, "history-seal.csv", "revision-groups")
    bad = conflicts(items, roads, vehicle / "vehicles/native", out)
    ranks = {
        (r["stage"], r["method"], r["subject"]): set(r["raw"].split())
        for r in csv_rows(vehicle / "selection.csv")
    }
    stages = (
        [("arrival", r["received"]) for r in items.values()]
        + [("final", max(r["received"] for r in items.values()))]
        + [
            ("later" + str(t), t)
            for t in sorted(
                {
                    a[-1]
                    for a in spec["anchors"]
                    if a[-1] > max(r["received"] for r in items.values())
                }
            )
        ]
    )
    identity = []
    orders = []
    for stage, cut in stages:
        pool = domains(items, spec["anchors"], roads, cut)
        hist = list(worlds(pool, bad, 0))
        names = {i: items[i]["id"] for i in pool}
        for i, k in names.items():
            if stage == "arrival" and items[i]["received"] != cut:
                continue
            choices = {w[i][0] for w in hist}
            identity.append(
                {"stage": stage, "subject": k, "candidates": " ".join(sorted(choices))}
            )
        for i, j in combinations(sorted(pool), 2):
            if (
                stage == "arrival"
                and max(items[i]["received"], items[j]["received"]) != cut
            ):
                continue
            a, b = names[i], names[j]
            order = invariant(hist, i, j)
            for m in ("Pair", "flat"):
                available = (
                    a in ranks["arrival" if stage == "arrival" else "final", m, b]
                )
                assert available or (
                    stage == "arrival" and len(pool) == 2 and m == "Pair"
                )
                orders.append(
                    {
                        "stage": stage,
                        "method": m,
                        "a": a,
                        "b": b,
                        "order": order if available else "U",
                    }
                )
    assert len(orders) == 153 * 5 * 2 and len(identity) == 18 * 5
    save(out / "choices.csv", identity)
    save(out / "orders.csv", orders)
    files = ("provenance.csv", "choices.csv", "orders.csv")
    save(out / "police-seal.csv", [{"file": p, "sha256": sha(out / p)} for p in files])


def grade(notes, out):
    for r in csv_rows(out / "police-seal.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    truth = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    rows = csv_rows(out / "provenance.csv")
    assert all(r["origin"] == truth[r["source"]]["origin"] for r in rows)
    print(
        "shared leads",
        sum(len(r["shared"].split()) for r in rows),
        "wrong origin",
        sum(
            truth[r["source"]]["origin"] != u for r in rows for u in r["shared"].split()
        ),
    )
    table = []
    for rows, label in (
        (csv_rows(out / "choices.csv"), "identity"),
        (csv_rows(out / "orders.csv"), "order"),
    ):
        for stage, m in sorted({(r["stage"], r.get("method", "full")) for r in rows}):
            good = wrong = held = conflict = 0
            for r in rows:
                if r["stage"] != stage or r.get("method", "full") != m:
                    continue
                if label == "identity":
                    options = r["candidates"].split()
                    if not options:
                        conflict += 1
                        continue
                    if len(options) > 1:
                        held += 1
                        continue
                    ok = truth[r["subject"]]["entity"] == options[0]
                else:
                    if r["order"] == "U":
                        held += 1
                        continue
                    a, b = (int(truth[r[k]]["truth_minute"]) for k in ("a", "b"))
                    ok = int(r["order"]) == int(a > b) - int(a < b)
                good += int(ok)
                wrong += int(not ok)
            table.append(
                {
                    "stage": stage,
                    "measure": label,
                    "search": m,
                    "correct": good,
                    "wrong": wrong,
                    "held": held,
                    "conflict": conflict,
                }
            )
    save(out / "police.csv", table)


if __name__ == "__main__":
    s, notes, prior, out = map(Path, sys.argv[1:])
    study(s, notes, prior, out)
    grade(notes, out)
