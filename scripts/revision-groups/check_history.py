"""Read the restored groups, then score filters and count obsolete agreements."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reader import load


def peers(mapping):
    return {
        (a, b) for a, b in combinations(sorted(mapping), 2) if mapping[a] == mapping[b]
    }


def compare(notes, out):
    verify(notes, out, "revision-seal.csv", "revision-groups")
    verify(notes, out, "vehicle-seal.csv", "report-bridge")
    restored = load(out / "recovered.json")
    history = load(out / "revisions.json")["revisions"]
    names = {}
    groups = {}
    log = []
    base = None
    previous = {}
    intake = {}
    for rev in history:
        tick = rev["tick"]
        current = restored.pop("rev" + str(tick))
        assert current == {m["id"]: m["group"] for m in rev["members"]}
        choices = {m["id"]: m["names"].split() for m in rev["members"]}
        groups[tick] = current
        names[tick] = choices
        shared = peers(current)
        lost = peers(previous) - shared
        new = shared - peers(previous)
        if rev["change"] == "receipt":
            assert not lost
            intake[rev["report"]] = tick
            base = tick
        if rev["change"] == "withdraw":
            assert not new and previous == groups[base]
        if rev["change"] == "restore":
            assert current == groups[base] and not lost and choices == names[base]
        log.append(
            {
                "tick": tick,
                "change": rev["change"],
                "report": rev["report"],
                "worlds": rev["worlds"],
                "groups": len(set(current.values())),
                "visible": len(current),
                "pairs": len(shared),
                "new_pairs": len(new),
                "obsolete": len(lost),
                "reopened": sum(
                    len(v) > 1 and len(names[base][k]) == 1 for k, v in choices.items()
                ),
                "lost_pairs": " ".join(a + "-" + b for a, b in sorted(lost)),
            }
        )
        previous = current
    assert not restored
    save(out / "history.csv", log)
    # Lock the orders implied by database memberships before loading truth.
    leads = csv_rows(out / "leads.csv")
    chosen = []
    for row in leads:
        k = row["subject"]
        tick = intake[k] if row["stage"] == "arrival" else base
        visible = groups[tick]
        rank = row["leads"].split()
        assert len(visible) == int(row["visible"]) and set(rank) <= visible.keys()
        common = [x for x in rank if visible[x] == visible[k]]
        chosen.append(
            {
                "stage": row["stage"],
                "method": row["method"],
                "subject": k,
                "tick": tick,
                "raw": " ".join(rank),
                "group": " ".join(common),
                "names": " ".join(names[tick][k]),
            }
        )
    save(out / "selection.csv", chosen)
    save(
        out / "history-seal.csv",
        [
            {"file": n, "sha256": sha(out / n)}
            for n in ("recovered.json", "history.csv", "selection.csv")
        ],
    )


def grade(notes, out):
    verify(notes, out, "history-seal.csv", "revision-groups")
    key = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    rows = csv_rows(out / "selection.csv")
    prior = {
        (r["stage"], r["method"], r["subject"]): r
        for r in csv_rows(notes / "report-bridge/choices.csv")
        if r["policy"] == "initial" and r["errors"] == "0"
    }
    for row in rows:
        old = prior.pop((row["stage"], row["method"], row["subject"]))
        assert old["strict"] == row["group"] and old["possible"] == row["names"]
    assert not prior
    results = []
    for stage in ("arrival", "final"):
        for method in ("single", "Pair", "flat"):
            subset = [r for r in rows if r["stage"] == stage and r["method"] == method]
            assert len(subset) == 18 and {r["subject"] for r in subset} == set(key)
            for policy in ("raw", "group"):
                counts = defaultdict(int)
                for row in subset:
                    target = key[row["subject"]]
                    ids = row["names"].split()
                    matches = [key[j] == target for j in row[policy].split()]
                    counts["first"] += bool(matches and matches[0])
                    counts["wrong_first"] += bool(matches and not matches[0])
                    counts["no_lead"] += not matches
                    counts["hits_three"] += any(matches[:3])
                    counts["links"] += len(matches)
                    counts["wrong_links"] += matches.count(False)
                    counts["identified"] += ids == [target]
                    counts["wrong_id"] += len(ids) == 1 and ids != [target]
                    counts["ambiguous"] += len(ids) > 1
                    counts["conflicts"] += not ids
                results.append(
                    {"stage": stage, "method": method, "order": policy, **counts}
                )
    save(out / "vehicles.csv", results)


if __name__ == "__main__":
    {"compare": compare, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
