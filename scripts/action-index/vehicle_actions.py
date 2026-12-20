"""Fresh graph search on accessible reports, using the common action index."""

import sys
from pathlib import Path

from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save
from packet import bank_for, checks
from reader import load
from reading import print_page
from witness import vector

from choose import METHODS, allocate
from fanout import offers, search


def run(s, notes, prior, out, *, inspect=None):
    verify(notes, out, "index.csv", "action-index")
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    graphs, _ = checks(notes)
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    obs = load(out / "observations/fiction.json")
    actions = load(out / "actions/fiction.json")
    links = load(prior / "links/fiction.json")
    sources = {
        "u" + str(i): r
        for i, r in enumerate(csv_rows(notes / "temporal-agreement/reports.csv"), 1)
    }
    available = {r["id"]: k for k, r in sources.items()}
    cases = csv_rows(out / "vehicles/police.csv")
    independent = {available[r["subject_report"]] for r in cases}
    assert len(cases) == 36 and len(independent) == 18
    results = []
    with graph(out / "graph") as execute:
        for case in cases:
            k = available[case["subject_report"]]
            visible = [
                j
                for j in sources
                if j in independent
                and (
                    case["stage"] == "final"
                    or int(sources[j]["received"]) <= int(sources[k]["received"])
                )
            ]
            assert len(visible) == int(case["retained"])
            first = [[j, 0, 0, len(bank[j][0][2])] for j in visible]
            all_rows = [
                [j, i, 0, len(span[2])]
                for j in visible
                for i, span in enumerate(bank[j])
            ]
            print_page(bank, all_rows, "lines", 16000)
            q = "Which plate characters were reported? " + bank[k][0][2]
            pairs = offers(
                bank, actions, obs, links, first, q, {}, dict.fromkeys(visible, 0)
            )
            captured = []

            def track(req, captured=captured):
                result = execute(req)
                captured.append(result)
                return result

            item = search(
                track,
                bank,
                actions,
                obs,
                pairs,
                q,
                vector(q),
                lambda j: vector(sources[j]["text"]),
            )
            if inspect is not None and pairs:
                item = inspect(case["stage"], case["subject_report"], item, captured[0])
            for m in METHODS:
                page, stats, used = allocate(bank, obs, first, item, m, q, 16000)
                assert all(r in all_rows for r in page["rows"])
                hits = [p[2] for p in used if p[0] == k]
                results.append(
                    {
                        "stage": case["stage"],
                        "report": case["subject_report"],
                        "method": m,
                        "chars": stats["chars"],
                        "offered": len(pairs),
                        "guided": int(bool(item["joint"])),
                        "used": len(used),
                        "destinations": " ".join(map(str, hits)),
                    }
                )
    if inspect is None:
        save(out / "vehicles.csv", results)
    return results


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
