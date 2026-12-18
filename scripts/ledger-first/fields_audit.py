"""Evaluate frozen event-field decisions. Keep benchmark labels out of the importer."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from competing_audit import meter, summarize
from competing_controls import CASES
from competing_panel import DEMO
from fields_ingest import import_scope
from fields_panel import names
from fields_trial import ARMS, MASKS, event, refs, select
from measure import save, sha
from neighbor_trial import proof
from observation_audit import verify_scores
from reader import digest, load
from resolve_audit import labels
from temporal_evaluate import compare, pickup


def controls(notes):
    data = []
    trials = []
    expected = []
    for name, phrase, a, b, ask in CASES:
        question = (
            "How many days between when I ordered supplies and when "
            + (phrase if phrase.startswith("Alex ") else "I plan to " + phrase)
            + "?"
        )
        rows = [event(x) for x in import_scope("demo", [(1, a), (2, b)])]
        q = refs("demo", question)[1][1]
        passed, hits, rivals = select(q, rows)
        trials.append({"q": q, "reports": rows})
        expected.append([passed, bool(rivals)])
        data.append(
            {
                "example": name,
                "expected": int(ask),
                "ask": int(bool(rivals)),
                "matched": int(ask == bool(rivals)),
                "hits": len(hits),
                **{"without_" + k: int(bool(select(q, rows, k)[2])) for k in MASKS},
            }
        )
    assert proof("Fields", {"trials": trials, "windows": []}) == [expected, []]
    save(notes / "controls.csv", data)
    print("controls", sum(x["matched"] for x in data), len(data))


def search(lab, prior, base, notes):
    rows = list(csv_rows(lab / "selection.csv"))
    groups = {k: g for k, _, _, g in labels(base)}
    assert len(groups) == 200 and sum(bool(v) for v in groups.values()) == 195
    old = {
        x["name"]: x for x in csv_rows(prior / "selection.csv") if x["arm"] == "pool"
    }
    cov = {(x["name"], x["arm"]): x for x in csv_rows(lab / "coverage.csv")}
    assert len(rows) == len(cov) == 600
    for r in rows:
        k, a = r["name"], r["arm"]
        g = groups[k]
        evidence = cov.pop((k, a))
        assert bool(g) == (evidence["status"] == "valid")
        assert evidence["chars"] == r["chars"] and int(r["chars"]) <= 16000
        if a == "pool":
            assert all(old[k][col] == r[col] for col in ("packet", "chars", "pairs"))
        options = [list(map(int, x.split("/"))) for x in r["pairs"].split()]
        correct = (
            [left in g[0] and right in g[1] for left, right in options] if g else []
        )
        r.update(
            complete=evidence["complete"],
            all_dates=evidence["all_dates"],
            top_one=int(any(correct[:1])) if g else "",
            top_three=int(any(correct)) if g else "",
        )
    save(notes / "selection.csv", rows)
    summarize(
        rows,
        ["complete", "all_dates", "top_one", "top_three"],
        notes / "search.csv",
        ARMS,
    )
    for file in ("inventory.csv", "filters.csv"):
        items = list(csv_rows(lab / file))
        save(notes / file, items)
        print(
            file,
            {
                k: sum(int(x[k]) for x in items)
                for k, v in items[0].items()
                if v.isdigit()
            },
        )
    (notes / "fields-axioms.txt").write_bytes(
        (lab / "build/fields-axioms.txt").read_bytes()
    )
    controls(notes)


def score(lab, prior, base, overlay, notes):
    files = ["grades.csv", "example.csv", "temporal.csv"]
    for file, keys in zip(files, [None, DEMO, names(lab)], strict=True):
        verify_scores(lab, prior, base, overlay, file, keys, ARMS)
        save(notes / file, list(csv_rows(lab / file)))
    all_scores = list(csv_rows(lab / "temporal.csv"))
    complete = {(r["name"], r["arm"]): r for r in all_scores}
    assert len(complete) == 600
    for file in files[:2]:
        for r in csv_rows(lab / file):
            assert complete[r["name"], r["arm"]] == r
    for r in csv_rows(prior / "grades.csv"):
        if r["arm"] == "pool":
            assert complete[r["name"], "pool"] == r
    guards = load(lab / "guards.json")
    for name, _, item in pickup(lab, ["clarify"], names(lab)):
        if name in guards:
            answer = load(lab / "answers" / (digest(item) + ".json"))
            assert (
                answer["text"] == guards[name] and answer["id"] == "local-clarification"
            )
        else:
            assert (
                complete[name, "fields"]["answer_hash"]
                == complete[name, "clarify"]["answer_hash"]
            )
    meter(lab, prior, notes, ARMS[:2], names(lab))
    compare(lab, ARMS, "pool")
    save(notes / "panel-comparison.csv", list(csv_rows(lab / "comparisons.csv")))
    summarize(all_scores, ["original", "corrected"], notes / "reader.csv", ARMS)
    exposed = {
        x["name"]
        for x in csv_rows(lab / "selection.csv")
        if x["arm"] == "fields" and x["changed"] == "1"
    }
    assert all(
        complete[k, "pool"]["answer_hash"] == complete[k, "fields"]["answer_hash"]
        for k in names(lab)
        if k not in exposed
    )
    subset = [r for r in all_scores if r["name"] in exposed]
    summarize(subset, ["original", "corrected"], notes / "exposed.csv", ARMS)
    print(Counter((r["arm"], r["corrected"]) for r in all_scores))
    save(
        notes / "hashes.csv",
        [
            {"path": x, "sha256": sha(lab / x)}
            for x in [
                *files,
                "inventory.csv",
                "filters.csv",
                "coverage.csv",
                "guards.json",
                "selection.csv",
                *[a + "/packets.json" for a in ARMS],
            ]
        ],
    )


if __name__ == "__main__":
    {"search": search, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
