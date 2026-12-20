"""An observation asks for a different direct report about the same vehicle."""

import json

from action_windows_revision import mask
from action_windows_tracks import compare, conflicts, consensus, domains, inputs, worlds
from client import DB
from measure import save
from pair_alignment_graph import history, projection
from role_match import METHODS, rank
from role_match_graph import lookup
from role_match_graph import projection as role_projection


def reports(notes, base, windows, out, parsed, checks, selector=rank, methods=METHODS):
    items, spec, roads, texts = inputs(notes, windows)
    for i, row in items.items():
        row["pattern"] = mask(row["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, base, out)
    cuts = sorted(
        {r["received"] for r in items.values()}
        | {a[-1] for a in spec["anchors"] if a[-1] > 0}
    )
    views = {}
    for stage in ("arrival", "final"):
        for i, r in items.items():
            cut = r["received"] if stage == "arrival" else cuts[-1]
            visible = {
                f"u{j}": [(0, len(t["text"]), t["text"])]
                for j, t in enumerate(texts)
                if j in items and j != i and items[j]["received"] <= cut
            }
            views[stage, i] = (texts[i]["text"], [], visible)
    with DB(base / "probe", out / "sightings.log") as db:
        links, _ = role_projection(db, views, parsed)
    snapshots = {}
    totals = {}
    rows = []
    pair_checks = []
    with DB(base / "probe", out / "trips.log") as db:
        db.run(
            "CREATE CONSTRAINT trip_key FOR (h:PossibleTrip) REQUIRE h.trip IS NODE KEY"
        )
        for cut in cuts:
            pool = domains(items, spec["anchors"], roads, cut)
            paths = list(worlds(pool, bad, 0))
            assert paths
            pairs = projection(db, cut, paths) if len(pool) > 1 else {}
            snapshot = snapshots[cut] = {}
            for (i, j), values in pairs.items():
                pair = items[i]["id"] + "-" + items[j]["id"]
                agrees = [int(w[i][0] == w[j][0]) for w in paths]
                order = {compare(w[i][1], w[j][1]) for w in paths}
                assert values["same"] == consensus(set(map(str, agrees))) and values[
                    "order"
                ] == consensus(set(map(str, order)))
                pair_checks.append(
                    [len(paths), sum(agrees), int(values["same"] == "1")]
                )
                for kind, value in values.items():
                    snapshot[pair, kind] = {
                        "pair": pair,
                        "kind": kind,
                        "value": value,
                        "tick": cut,
                        "cut": cut,
                    }
            totals[cut] = {"cut": cut, "worlds": len(paths), "recorded": 0}
            for (stage, i), (query, _, mat) in views.items():
                if (items[i]["received"] if stage == "arrival" else cuts[-1]) != cut:
                    continue
                assert set(mat) == {f"u{j}" for j in pool if j != i}
                choices, decisions = selector(
                    mat, [query], parsed, lookup(links, mat), {j: False for j in pool}
                )
                checks.extend(decisions)
                compatible = {
                    j
                    for j in pool
                    if j != i and pairs[tuple(sorted((i, j)))]["same"] == "1"
                }

                def rid(j, source=i):
                    assert j != source
                    return items[j]["id"]

                row = {
                    "report": items[i]["id"],
                    "stage": stage,
                    "cut": cut,
                    "vehicle": consensus({w[i][0] for w in paths}),
                    "available": len(mat),
                    "agreed": len(compatible),
                    "history": rid(min(compatible)) if compatible else "",
                }
                for m in methods:
                    ids = [t for t, _ in choices[m][0]]
                    row[m] = rid(ids[0]) if ids else ""
                    row[m + "_safe"] = next(
                        (rid(j) for j in ids if j in compatible), ""
                    )
                rows.append(row)
        history(db, snapshots, totals)
    assert len(rows) == 36
    save(out / "reports-run.csv", rows)
    save(out / "history.csv", list(totals.values()))
    (out / "pair-checks.json").write_text(
        json.dumps(pair_checks, separators=(",", ":"))
    )
