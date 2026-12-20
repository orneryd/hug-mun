"""Independent report IDs set the evaluation unit, never the answer vehicle."""

import sys
from pathlib import Path

from clauses import csv_rows
from discover import graph, save
from fields import expand, propose, request, select
from identity_slots_dates import verify
from offer import MODES, pack
from packet import bank_for, checks
from prewrite import encode
from reader import load
from timeline_axes import keywords
from witness import vector


def run(s, notes, prior, out, *, matcher=None, session=graph):
    verify(notes, prior, "input-seal.csv", "assertion-links")
    graphs, _ = checks(notes)
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    links = load(prior / "links/fiction.json")
    sources = {
        "u" + str(i): r
        for i, r in enumerate(csv_rows(notes / "temporal-agreement/reports.csv"), 1)
    }
    for k, parts in bank.items():
        assert all(sources[k]["text"][a:b] == raw for a, b, raw, *_ in parts)
    lookup = {r["id"]: k for k, r in sources.items()}
    cases = list(csv_rows(out / "police.csv"))
    keys = sorted(
        {lookup[c["subject_report"]] for c in cases}, key=lambda k: int(k[1:])
    )
    assert len(keys) == 18 and len(cases) == 36
    rows = []
    with session(out) as execute:
        for case in cases:
            k = lookup[case["subject_report"]]
            visible = [
                j
                for j in keys
                if case["stage"] == "final"
                or int(sources[j]["received"]) <= int(sources[k]["received"])
            ]
            assert k in visible and len(visible) == int(case["retained"])
            first = [[j, 0, 0, len(bank[j][0][2])] for j in visible]
            # The unseen part of this report is kept out of the question.
            q = "Which plate characters were reported? " + bank[k][0][2]
            want = keywords(q)
            priority = {j: 0 for j in visible}
            evidence = None
            if matcher is not None:
                choices, evidence = matcher(bank, links, first, q, priority)
            else:
                choices = propose(
                    bank,
                    expand(bank, links, first) if out.name == "source" else links,
                    first,
                    request("Which plate characters were reported?"),
                    want,
                    {},
                    priority,
                )
            chosen, stats = select(
                execute,
                bank,
                choices,
                q,
                vector(q),
                lambda j: vector(sources[j]["text"]),
                evidence=evidence,
            )
            complete = [
                [j, i, 0, len(r[2])] for j in visible for i, r in enumerate(bank[j])
            ]
            body, view = encode(bank, complete)
            assert set(view) == set(visible) and len(body) <= 16000
            for mode in MODES:
                interim, used = pack(
                    bank,
                    first,
                    chosen[mode],
                    want,
                    {},
                    priority,
                    limit=16000,
                    conserve=True,
                )
                assert len(used) == len(chosen[mode]) and all(
                    r in complete for r in interim
                )
                rows.append(
                    {
                        "stage": case["stage"],
                        "report": case["subject_report"],
                        "method": mode,
                        "chars": len(body),
                        "offers": len(choices),
                        "groups": stats["groups"],
                        "paths": stats[mode],
                        "eligible": int(k in choices),
                        "own": int(any(j == k for j, _, _ in used)),
                        "destination": next((b for j, _, b in used if j == k), -1),
                    }
                )
    save(out / "vehicles.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
