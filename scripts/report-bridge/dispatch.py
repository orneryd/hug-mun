"""Choose leads on synthetic reports at receipt and after subsequent evidence."""

import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import print_page
from source_inventory import arrangement
from witness import vector

from bridge import Index, retrieve
from deliver import allocate


def run(s, notes, out):
    verify(notes, out, "index.csv", "action-index")
    verify(notes, out, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    cues = load(out / "actions/fiction.json")
    obs = load(out / "observations/fiction.json")
    sources = {
        "u" + str(i): r
        for i, r in enumerate(csv_rows(notes / "temporal-agreement/reports.csv"), 1)
    }
    cases = csv_rows(out / "vehicles/police.csv")
    allowed = {r["subject_report"] for r in cases}
    keys = {r["id"]: k for k, r in sources.items() if r["id"] in allowed}
    assert len(keys) == 18 and len(cases) == 36
    vectors = {k: vector(sources[k]["text"]) for k in keys.values()}
    results = []
    with graph(out / "vehicles") as execute:
        for case in cases:
            subject = case["subject_report"]
            k = keys[subject]
            visible = {
                u: bank[u]
                for u in keys.values()
                if case["stage"] == "final"
                or int(sources[u]["received"]) <= int(sources[k]["received"])
            }
            assert len(visible) == int(case["retained"])
            index = Index(visible, cues)
            rows = [[k, j, 0, len(x[2])] for j, x in enumerate(bank[k])]
            q = sources[k]["text"]
            sim = {u: round(float(np.dot(vectors[k], vectors[u])), 6) for u in visible}
            single, multi, n = index.select(q, rows, sim)
            for label, pairs in (("single", single), ("multi", multi)):
                rec = retrieve(
                    execute, index, obs, pairs, q, vectors[k], vectors.__getitem__
                )
                rec["pairs"] = pairs
                for method in ("single",) if label == "single" else ("Pair", "flat"):
                    page, stats = allocate(visible, obs, rows, q, rec, method, 16000)
                    hits = [
                        sources[pairs[i][1][0]]["id"]
                        for i in rec["flat" if method == "flat" else "joint"]
                    ]
                    assert (
                        stats["used"] == len(hits)
                        and not stats["removed"]
                        and subject not in hits
                    )
                    assert set(hits) == {
                        sources[u]["id"] for u, j, a, b in page["rows"] if u != k
                    }
                    # Charge a second, full-account read for the separately evaluated assignment control.
                    allrows = arrangement(
                        [
                            [u, j, 0, len(x[2])]
                            for u in visible
                            for j, x in enumerate(bank[u])
                        ]
                    )
                    size = len(print_page(visible, allrows, "lines", 16000)[0])
                    results.append(
                        {
                            "stage": case["stage"],
                            "subject": subject,
                            "method": method,
                            "visible": len(visible),
                            "channels": n,
                            "offered": len(pairs),
                            "guided": int(bool(rec["joint"])),
                            "chars": stats["chars"],
                            "all_chars": size,
                            "leads": " ".join(hits),
                        }
                    )
    assert len(results) == 108
    save(out / "leads.csv", results)
    save(
        out / "vehicle-seal.csv",
        [{"file": "leads.csv", "sha256": sha(out / "leads.csv")}],
    )


def score(notes, out):
    verify(notes, out, "vehicle-seal.csv", "report-bridge")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    rows = csv_rows(out / "leads.csv")
    records = []
    for stage in ("arrival", "final"):
        for method in ("single", "flat", "Pair"):
            part = [r for r in rows if r["stage"] == stage and r["method"] == method]
            assert len(part) == 18
            correct = wrong = three = anywhere = has = incorrect = possible = 0
            for r in part:
                who = r["subject"]
                group = [p["subject"] for p in part[: int(r["visible"])]]
                assert who in group
                possible += any(truth[x] == truth[who] for x in group if x != who)
                hits = r["leads"].split()
                assert all(x in group and x != who for x in hits)
                match = [truth[x] == truth[who] for x in hits]
                has += bool(match)
                correct += bool(match and match[0])
                wrong += bool(match and not match[0])
                incorrect += match[:3].count(False)
                three += any(match[:3])
                anywhere += any(match)
            records.append(
                {
                    "stage": stage,
                    "method": method,
                    "eligible": possible,
                    "searched": sum(int(r["offered"]) > 0 for r in part),
                    "returned": has,
                    "first": correct,
                    "wrong_first": wrong,
                    "any_three": three,
                    "wrong_in_three": incorrect,
                    "any": anywhere,
                    "max_chars": max(int(r["chars"]) for r in part),
                }
            )
    save(out / "dispatch.csv", records)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
