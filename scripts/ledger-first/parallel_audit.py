"""Retrospective diagnostic only. Reference keys must never enter selection."""

import sys
from collections import defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from endpoint_refs import fragments
from field_retain import mentions
from independent_gate import accepts, calendar, ledger, resolve
from measure import save, sha
from parallel_search import passage
from reader import load
from resolve_audit import labels


def run(s, out):
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    keys = {
        name: (q, groups, reference(q))
        for name, q, _, groups in labels(s / "beam-full-2026-12-17")
        if groups
    }
    scope = None
    audit = []
    pairs = []
    for r, p in zip(
        csv_rows(out / "retrieval.csv"), csv_rows(out / "predictions.csv"), strict=True
    ):
        name = r["name"]
        if r["arm"] != "parallel" or name not in keys:
            continue
        q, groups, points = keys[name]
        key = name.rsplit("-", 1)[0]
        if key != scope:
            scope = key
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (key + ".json")))
            store = load(s / "temporal-fields-v1/store" / (key + ".json"))
            index, _ = ledger(key, raw, store, True)
            by_turn = defaultdict(list)
            for x in store:
                if x["day"]:
                    by_turn[x["turn"]].append(x)
        turns = list(map(int, r["turns"].split()))
        visible = {i: passage(raw[i]) for i in turns}
        local = {
            i: [x for x in index[i] if x["quote"] in text]
            for i, text in visible.items()
        }
        refs = fragments(q["question"]) or ("", "")
        for side, g, target, ref in zip("ab", groups, points, refs, strict=True):
            ids = g & visible.keys()
            marked = any(
                compatible([y, m, d], target)
                for t in ids
                for _, _, m, d, y in mentions(visible[t])
            )
            stored = [
                x
                for t in ids
                for x in by_turn[t]
                if marked
                and compatible(list(calendar(x)), target)
                and raw[t][x["lo"] : x["hi"]] in visible[t]
            ]
            kept = [
                x
                for t in ids
                for x in local[t]
                if marked and compatible(list(calendar(x)), target)
            ]
            actual = [x for x in kept if x["occurred"]]
            full = [x for x in actual if x["ordinal"]]
            a, candidate = (
                resolve(scope, ref, turns, local, True) if ref else (None, None)
            )
            accepted = bool(a and accepts(a))
            assert int(p[side]) == (a["turn"] if accepted else 0)
            chosen = bool(accepted and candidate in full)
            audit.append(
                {
                    "name": name,
                    "side": side,
                    "source": int(bool(ids)),
                    "dated": int(marked),
                    "stored": int(bool(stored)),
                    "stored_year": int(any(x["year"] for x in stored)),
                    "retained": int(bool(kept)),
                    "plan": int(any(x["planned"] for x in kept)),
                    "occurred": int(bool(actual)),
                    "full_occurrence": int(bool(full)),
                    "selected_full": int(chosen),
                }
            )
            if int(p["a"]) and int(p["b"]):
                pairs.append(
                    {
                        "name": name,
                        "side": side,
                        "expected_source": int(a["turn"] in ids),
                        "compatible_day": int(
                            compatible(list(calendar(candidate)), target)
                        ),
                        "occurrence": int(candidate["occurred"]),
                        "planned": int(candidate["planned"]),
                        "year": int(bool(candidate["year"])),
                    }
                )
    assert len(audit) == 390
    save(out / "audit.csv", audit)
    save(out / "paired-endpoints.csv", pairs)
    save(
        out / "stages.csv",
        [
            {
                "stage": k,
                "sides": sum(x[k] for x in audit),
                "pairs": sum(
                    x[k] * y[k] for x, y in zip(audit[::2], audit[1::2], strict=True)
                ),
            }
            for k in list(audit[0])[2:]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
