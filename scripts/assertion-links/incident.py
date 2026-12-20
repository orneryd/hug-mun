"""Check provisional paths on visible fictional statements, keeping original reports."""

import sys
from pathlib import Path

from clauses import csv_rows
from discover import graph, save
from identity_slots_dates import verify
from offer import offers, pack, select
from packet import bank_for, checks
from prewrite import encode
from reader import load
from timeline_axes import keywords
from witness import vector


def run(s, notes, out):
    verify(notes, out, "input-seal.csv", "assertion-links")
    graphs, _ = checks(notes)
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    links = load(out / "links/fiction.json")
    reports = list(csv_rows(notes / "temporal-agreement/reports.csv"))
    sources = {"u" + str(i): r for i, r in enumerate(reports, 1)}
    for k, rows in bank.items():
        assert all(sources[k]["text"][a:b] == raw for a, b, raw, *_ in rows)
    ids = {r["id"]: k for k, r in sources.items()}
    # Use the verified independent-origin inventory from the earlier control.
    visible = {ids[r["subject_report"]] for r in csv_rows(out / "police.csv")}
    assert len(visible) == 18
    answers = []
    with graph(out) as execute:
        for case in csv_rows(out / "police.csv"):
            stage = case["stage"]
            k = ids[case["subject_report"]]
            keys = sorted(
                [
                    j
                    for j in visible
                    if stage == "final"
                    or int(sources[j]["received"]) <= int(sources[k]["received"])
                ],
                key=lambda j: int(j[1:]),
            )
            assert len(keys) == int(case["retained"]) and k in keys
            text = sources[k]["text"]
            want = keywords(text)
            first = [[j, 0, 0, len(bank[j][0][2])] for j in keys]
            priority = {j: 0 for j in keys}
            possible = offers(bank, links, first, want, {}, priority)
            chosen, stats = select(
                execute,
                bank,
                possible,
                text,
                vector(text),
                lambda j: vector(sources[j]["text"]),
            )
            # The initial openings are a retrieval probe. Return all remaining statements too.
            rows, applied = pack(
                bank,
                first,
                chosen["Pair"],
                want,
                {},
                priority,
                limit=16000,
                conserve=True,
            )
            assert len(applied) == len(chosen["Pair"])
            complete = [
                [j, i, 0, len(r[2])] for j in keys for i, r in enumerate(bank[j])
            ]
            assert all(row in complete for row in rows)
            body, view = encode(bank, complete)
            assert len(body) <= 16000 and set(view) == set(keys)
            answers.append(
                {
                    "stage": stage,
                    "report": case["subject_report"],
                    "chars": len(body),
                    "assertions": len(complete),
                    "offers": len(possible),
                    "groups": stats["groups"],
                    "pair": stats["Pair"],
                    "neighbor": stats["Neighbor"],
                    "shuffle": stats["Shuffle"],
                    "possible": case["possible"],
                }
            )
    save(out / "incidents.csv", answers)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
