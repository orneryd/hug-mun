"""Open the evaluation labels after packet freeze. Compare each stage and both controls."""

import sys
from pathlib import Path

from clauses import csv_rows
from competing_audit import meter, summarize
from fields_panel import names
from measure import save, sha
from observation_audit import verify_scores
from partial_trial import ARMS
from reader import digest, load
from resolve_audit import labels


def exposed(lab):
    return {
        r["name"]
        for r in csv_rows(lab / "selection.csv")
        if r["arm"] == "chain" and r["changed"] == "1"
    }


def contrasts(lab, notes, file, rows, metrics):
    changed = exposed(lab)
    summarize(rows, metrics, notes / file, ARMS)
    summarize(rows, metrics, notes / ("controls-" + file), ["pool", "chain"])
    summarize(rows, metrics, notes / ("strict-" + file), ["fields", "chain"])
    summarize(
        [r for r in rows if r["name"] in changed],
        metrics,
        notes / ("exposed-" + file),
        ARMS,
    )


def verify_selection(lab, prior, base, notes, arms):
    rows = list(csv_rows(lab / "selection.csv"))
    cov = {(r["name"], r["arm"]): r for r in csv_rows(lab / "coverage.csv")}
    old = {(r["name"], r["arm"]): r for r in csv_rows(prior / "selection.csv")}
    groups = {n: g for n, _, _, g in labels(base)}
    packets = {a: load(lab / a / "packets.json") for a in arms}
    assert (
        len(rows) == len(cov) == 200 * len(arms)
        and sum(map(bool, groups.values())) == 195
    )
    for r in rows:
        n, a = r["name"], r["arm"]
        g = groups[n]
        e = cov.pop((n, a))
        assert bool(g) == (e["status"] == "valid")
        t = packets[a][n]["evidence"]
        assert (
            digest(t) == r["packet"]
            and len(t) == int(e["chars"]) == int(r["chars"]) <= 16000
        )
        if a in arms[:2]:
            assert all(old[n, a][k] == r[k] for k in ("packet", "chars", "pairs"))
        options = [list(map(int, x.split("/"))) for x in r["pairs"].split()]
        hits = [u in g[0] and v in g[1] for u, v in options] if g else []
        r.update(
            complete=e["complete"],
            all_dates=e["all_dates"],
            top_one=int(any(hits[:1])) if g else "",
            top_three=int(any(hits)) if g else "",
        )
    save(notes / "selection.csv", rows)
    return rows


def search(lab, prior, base, notes):
    rows = verify_selection(lab, prior, base, notes, ARMS)
    contrasts(
        lab,
        notes,
        "search.csv",
        rows,
        ["complete", "all_dates", "top_one", "top_three"],
    )
    (notes / "partial-axioms.txt").write_bytes(
        (lab / "build/partial-axioms.txt").read_bytes()
    )


def verify_panel(lab, prior, base, overlay, notes, arms):
    data = {}
    for file, keys in [("grades.csv", None), ("temporal.csv", names(lab))]:
        verify_scores(lab, prior, base, overlay, file, keys, arms)
        rows = list(csv_rows(lab / file))
        data[file] = {(r["name"], r["arm"]): r for r in rows}
        for r in csv_rows(prior / file):
            if r["arm"] in arms[:2]:
                assert data[file][r["name"], r["arm"]] == r
        save(notes / file, rows)
    assert all(data["temporal.csv"][k] == r for k, r in data["grades.csv"].items())
    meter(lab, prior, notes, arms, names(lab))
    return data


def score(lab, prior, base, overlay, notes):
    data = verify_panel(lab, prior, base, overlay, notes, ARMS)
    metrics = ["original", "corrected"]
    summarize(data["grades.csv"].values(), metrics, notes / "panel.csv", ARMS)
    contrasts(lab, notes, "reader.csv", list(data["temporal.csv"].values()), metrics)
    # Compare changes in source selection with changes in awarded credit.
    selection = {(r["name"], r["arm"]): r for r in csv_rows(notes / "selection.csv")}
    deltas = []
    for name in names(lab):
        a, b = selection[name, "fields"], selection[name, "chain"]
        old, new = (
            data["temporal.csv"][name, "fields"],
            data["temporal.csv"][name, "chain"],
        )
        if a["packet"] == b["packet"]:
            assert old == new | {"arm": "fields"}
            continue
        deltas.append(
            {
                "name": name,
                "first_pair_change": int(b["top_one"]) - int(a["top_one"])
                if a["top_one"]
                else "",
                **{k: float(new[k]) - float(old[k]) for k in metrics},
            }
        )
    save(notes / "deltas.csv", deltas)
    save(
        notes / "hashes.csv",
        [
            {"path": x, "sha256": sha(lab / x)}
            for x in [
                "grades.csv",
                "temporal.csv",
                "paths.json",
                "selection.csv",
                "coverage.csv",
                *[a + "/packets.json" for a in ARMS],
            ]
        ],
    )


if __name__ == "__main__":
    {"search": search, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
