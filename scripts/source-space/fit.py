"""Test reading costs after the winners and the prior packets are fixed."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load

from reading import print_page, repack

ARMS = (
    "linked",
    "source",
    "Flat",
    "trimFirst",
    "fixedFirst",
    "lineFirst",
    "fixed",
    "lines",
    "both",
    "Pair",
)


def union(rows, joint, first):
    anchors = {(k, j) for k, j, *_ in rows}
    return joint + [p for p in first if p not in joint and tuple(p[:2]) in anchors]


def fit(s, notes, old, out):
    verify(notes, old, "seal.csv", "measure-paths")
    verify(notes, old, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    winners = load(old / "winners.json")
    logs = {r["name"]: r for r in csv_rows(old / "paths.csv")}
    directory = out / "pack"
    directory.mkdir()
    files = []
    costs = []
    for path in sorted((old / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", path.stem, graphs[path.stem])
        obs = load(old / "observations" / path.name)
        blind = load(s / "beam-m3-2026-12-17/data" / path.stem / "blind.json")
        result = {}
        for name, prior in load(path).items():
            q = blind[int(name.rsplit("-", 1)[1]) - 1]["question"]
            chosen = winners.pop(name)
            log = logs.pop(name)
            joint, first = chosen["Pair"], chosen["Flat"]
            pages = {
                "linked": prior["linked"],
                "source": prior["Pair"],
                "Flat": prior["Flat"],
            }
            row = {"name": name, "offers": log["offers"], "explicit": log["explicit"]}
            for m, layout, source, selected in (
                ("Pair", "trim", "Pair", joint),
                ("trimFirst", "trim", "Flat", first),
                ("fixed", "fixed", "Pair", joint),
                ("fixedFirst", "fixed", "Flat", first),
                ("lines", "lines", "Pair", joint),
                ("lineFirst", "lines", "Flat", first),
                ("both", "lines", "Pair", union(prior["Pair"], joint, first)),
            ):
                pages[m], stats = repack(bank, obs, prior[source], selected, q, layout)
                if m != "both":
                    assert len(selected) == int(log[source])
                    assert stats["offered"] == len(selected) - int(
                        log[source + "_used"]
                    )
                for k, v in stats.items():
                    row[m + "_" + k] = v
            result[name] = pages
            costs.append(row)
        dest = directory / path.name
        dest.write_text(json.dumps(result, separators=(",", ":")))
        files.append(dest)
        print(path.stem, flush=True)
    assert len(files) == 100 and len(costs) == 2000 and not winners and not logs
    save(out / "paths.csv", costs)
    files.append(out / "paths.csv")
    save(
        out / "seal.csv",
        [{"file": str(p.relative_to(out)), "sha256": sha(p)} for p in files],
    )


def vehicles(s, notes, out):
    graphs, _ = checks(notes)
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    sources = {
        "u" + str(i): r
        for i, r in enumerate(csv_rows(notes / "temporal-agreement/reports.csv"), 1)
    }
    keys = {r["id"]: k for k, r in sources.items()}
    cases = csv_rows(out / "vehicles/police.csv")
    reports = {keys[r["subject_report"]] for r in cases}
    assert len(reports) == 18 and len(cases) == 36
    obs = load(out / "observations/fiction.json")
    summary = []
    for stage in ("arrival", "final"):
        sizes = {m: [] for m in ("trim", "fixed", "lines")}
        for case in cases:
            if case["stage"] != stage:
                continue
            k = keys[case["subject_report"]]
            visible = sorted(
                (
                    j
                    for j in reports
                    if stage == "final"
                    or int(sources[j]["received"]) <= int(sources[k]["received"])
                ),
                key=lambda k: int(k[1:]),
            )
            assert len(visible) == int(case["retained"])
            rows = [
                [j, i, 0, len(r[2])] for j in visible for i, r in enumerate(bank[j])
            ]
            _, baseline = print_page(bank, rows, "usual", 16000)
            for m, counts in sizes.items():
                page, stats = repack(bank, obs, rows, [], "", m, 16000)
                assert stats["used"] == stats["trimmed"] == 0
                _, check = print_page(
                    bank, rows, "usual" if m == "trim" else page["mode"], 16000
                )
                assert check == baseline
                counts.append(stats["chars"])
        for m, counts in sizes.items():
            assert len(counts) == 18
            summary.append(
                {
                    "stage": stage,
                    "format": m,
                    "unchanged": len(counts),
                    "max_chars": max(counts),
                }
            )
    save(out / "vehicle-space.csv", summary)


if __name__ == "__main__":
    s, notes, old, out = map(Path, sys.argv[1:])
    vehicles(s, notes, old)
    fit(s, notes, old, out)
