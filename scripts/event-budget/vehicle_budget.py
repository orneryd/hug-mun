"""Check the allocator against all eligible fictional reports at each cutoff."""

import sys
from pathlib import Path

from action_windows_tracks import domains
from clauses import csv_rows
from discover import graph, save
from intact_police import options
from reserve import candidates, encode, keywords, reserve
from witness import before, conflicts, inputs, mask, vector


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out)
    states, changes = before(items, spec, roads, bad)
    turn = {r["id"]: r["received"] for r in items.values()}
    text = {r["id"]: texts[i]["text"] for i, r in items.items()}
    vec = {k: vector(x) for k, x in text.items()}
    rows = []
    initial = [x for x in spec["anchors"] if x[-1] <= min(turn.values())]
    with graph(out) as db:
        for stage in ["arrival", "final"]:
            for i, r in items.items():
                k = r["id"]
                cut = turn[k] if stage == "arrival" else max(states)
                ids = [items[j]["id"] for j in states[cut]]
                reports = [
                    {"ID": j, "Turn": turn[j], "Vector": vec[j], "Text": text[j]}
                    for j in ids
                ]
                paths = [(a, b) for a, b in changes if turn[a] <= cut]
                result = db(
                    {
                        "Query": text[k],
                        "Vector": vec[k],
                        "Cut": cut,
                        "Links": paths,
                        "Adjacent": [],
                        "Reports": reports,
                    }
                )
                # A complete incident report is the atomic record here. Never discard qualifiers.
                mapping = {j: "u" + str(turn[j]) for j in ids}
                bank = {mapping[j]: [[0, len(text[j]), text[j]]] for j in ids}
                assert len(bank) == len(ids)
                want = keywords(text[k])
                choices = candidates(bank, bank, want, {w: 1 for w in want})
                rank = result["Joint"] or result["Flat"]
                initial_rows, n = reserve(choices, [mapping[j] for j in rank], 16000)
                initial_body, initial_view = encode(bank, initial_rows)
                assert n == len(initial_body) and set(initial_view) == {
                    mapping[j] for j in rank
                }
                pool = domains(items, initial, roads, cut)
                subset = {j for j in pool if items[j]["id"] in rank}
                limited = options(pool, bad, i, subset - {i}) if i in subset else set()
                expanded = list(dict.fromkeys(rank + sorted(ids, key=turn.get)))
                selected, cost = reserve(choices, [mapping[j] for j in expanded], 16000)
                body, view = encode(bank, selected)
                assert len(body) == cost <= 16000 and set(view) == set(bank), (
                    stage,
                    k,
                    cost,
                    len(body),
                    len(rank),
                    len(ids),
                    len(choices),
                    set(bank) - set(view),
                )
                assert all(view[mapping[j]][0][2] == text[j] for j in ids)
                rows.append(
                    {
                        "stage": stage,
                        "subject_report": k,
                        "ranked_chars": n,
                        "ranked": len(rank),
                        "target": int(i in subset),
                        "limited": " ".join(sorted(limited)),
                        "chars": cost,
                        "retained": len(view),
                        "path": int(bool(result["Joint"])),
                        "possible": " ".join(sorted(states[cut][i])),
                        "solver": " ".join((result["Joint"] or [])[:2]),
                    }
                )
    save(out / "police.csv", rows)
    saved = {
        (r["stage"], r["subject_report"]): r
        for r in csv_rows(out / "control/witness.csv")
    }
    for r in rows:
        old = saved.pop((r["stage"], r["subject_report"]))
        assert all(r[key] == old[key] for key in ["solver", "possible"])
    assert len(rows) == 36 and not saved


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
