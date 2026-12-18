"""Scoring only. Inspect ordered references, quantities and final answers independently."""

import ast
import sys
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from axes_trial import excerpt
from clauses import csv_rows
from clock_dates import STAMP, dates
from endpoint_refs import clauses
from measure import files, group_sources, save, sha, unpack
from observation_audit import verify_scores
from reader import load
from resolve_panel import MAIN
from resolve_trial import ARMS
from temporal_evaluate import compare


def labels(base):
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            key = f"{split}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            for i, q in enumerate(
                ast.literal_eval(raw["probing_questions"])["temporal_reasoning"], 1
            ):
                assert list(q["source_chat_ids"]) == ["first_event", "second_event"]
                groups = group_sources(q, turns)
                ok = all(any(g) for g in groups) and all(
                    len(opts) <= 1 for g in groups for opts in g
                )
                yield (
                    f"{key}-{i}",
                    q,
                    turns,
                    [{int(x[1:]) for opts in g for x in opts} for g in groups]
                    if ok
                    else None,
                )


def metric(a, b, groups):
    pair = bool(a and b and a != b)
    x, y = groups
    ordered = pair and a in x and b in y
    both = pair and all(g & {a, b} for g in groups)
    return int(pair), int(both), int(ordered)


def audit(lab, base, axes, notes):
    results = []
    selected = load(lab / "selected.json")
    masked = load(lab / "masked.json")
    requests = set()
    for name, sides in selected.items():
        for s, source in zip(sides, masked[name], strict=True):
            assert source == {k: s[k] for k in source}
            assert bool(s["key"]) == (bool(s["choices"]) and not s["locked"])
            if s["key"]:
                vote = load(lab / "ref-cache" / (s["key"] + ".json"))
                assert vote["key"] == s["key"]
                assert vote["role"] == ("UABC"[s["vote"]])
                requests.add(s["key"])
            else:
                assert not s["vote"]
    assert requests == {p.stem for p in (lab / "ref-cache").glob("*.json")}
    print("unique requests", len(requests))
    panels = load(lab / "guarded/packets.json")
    trace = {(r["arm"], r["name"]): r for r in csv_rows(lab / "decisions.csv")}
    previous = {r["name"]: r for r in csv_rows(axes / "decisions.csv")}
    sides = []
    for name, q, turns, groups in labels(base):
        if not groups:
            continue
        p = panels[name]
        assert p["question"] == q["question"]
        options = selected[name]
        ids = [{c["turn"] for c in side["choices"]} for side in options] or [
            set(),
            set(),
        ]
        first = [
            side["choices"][0]["turn"] if side["choices"] else 0 for side in options
        ] or [0, 0]
        r = {
            "name": name,
            "visible": int(all(g & set(p["ids"]) for g in groups)),
            "distinct_possible": int(any(a != b for a, b in product(*groups))),
            "parsed": int(bool(options)),
            "shortlist": int(any(metric(a, b, groups)[2] for a, b in product(*ids))),
        }
        for arm in ("epoch_raw", "rank1", *ARMS):
            if arm == "epoch_raw":
                a, b = [int(previous[name][k]) for k in ("start", "end")]
            elif arm == "rank1":
                a, b = first
            else:
                x = trace[arm, name]
                a, b = int(x["first"]), int(x["second"])
                assert int(x["pair"]) == metric(a, b, groups)[0]
            for col, num in zip(
                ("pair", "complete", "ordered"), metric(a, b, groups), strict=True
            ):
                r[arm + "_" + col] = num
        target = {d for v in q["time_points"] for _, _, d in dates(v) if d}
        r["targets"] = int(len(target) >= 2)
        r["in_packet"] = int(
            r["targets"] and target <= {d for _, _, d in dates(p["evidence"]) if d}
        )
        drawn = []
        for i, side in enumerate(options):
            t = int(trace["fallback", name][("first", "second")[i]])
            role = "lock" if side["locked"] else ("asked" if side["key"] else "empty")
            sides.append(
                {
                    "name": name,
                    "side": i,
                    "route": role,
                    "available": int(bool(ids[i] & groups[i])),
                    "chosen": int(bool(t)),
                    "hit": int(t in groups[i]),
                    "top_hit": int(first[i] in groups[i]),
                }
            )
            if t:
                idx = side["choices"][(side["locked"] or side["vote"]) - 1]["index"]
                text = clauses(turns[t - 1]["content"])[idx]
                # The original message may end with a synthetic turn marker.
                drawn.append(text.split("->->")[0].strip())
        r["both_stamped"] = int(
            r["fallback_pair"] and all(STAMP.search(s) for s in drawn)
        )
        r["in_clauses"] = int(
            r["fallback_pair"]
            and r["targets"]
            and target <= {d for text in drawn for _, _, d in dates(text) if d}
        )
        r["in_turns"] = int(
            r["fallback_pair"]
            and r["targets"]
            and target
            <= {
                d
                for k in ("first", "second")
                for _, _, d in dates(
                    excerpt(p["evidence"], int(trace["fallback", name][k]))
                )
                if d
            }
        )
        results.append(r)
    assert len(results) == 195 and sum(r["visible"] for r in results) == 169
    for k in list(results[0])[1:]:
        print(k, sum(r[k] for r in results))
    for role in ["lock", "asked", "empty"]:
        rows = [s for s in sides if s["route"] == role]
        print(
            role,
            len(rows),
            {
                k: sum(s[k] for s in rows)
                for k in ("available", "chosen", "hit", "top_hit")
            },
        )
    save(notes / "matches.csv", results)
    save(notes / "sides.csv", sides)
    # Paired conversation resampling. Omit draws without a pair for precision.
    scopes = sorted({r["name"].rsplit("-", 1)[0] for r in results})
    draw = np.random.default_rng(20261217).integers(
        len(scopes), size=(10000, len(scopes))
    )

    def total(key):
        grouped = Counter()
        for r in results:
            grouped[r["name"].rsplit("-", 1)[0]] += r[key] if key else 1
        return np.array([grouped[s] for s in scopes])[draw].sum(axis=1)

    for base_arm in ["locked", "rank1"]:
        for label in ["complete", "ordered"]:
            for denom in ("", "_pair"):

                def rate(arm, denom=denom, label=label):
                    n = total(arm + denom if denom else "")
                    return total(arm + "_" + label) / np.where(n, n, np.nan)

                delta = rate("fallback") - rate(base_arm)
                print(
                    base_arm,
                    label,
                    denom or "all",
                    np.isfinite(delta).sum(),
                    np.nanquantile(delta, [0.025, 0.975]) * 100,
                )


def grades(lab, prior, base, overlay, notes):
    verify_scores(lab, prior, base, overlay, "grades.csv", None, MAIN)
    compare(lab, MAIN, "guarded")
    frozen = {(r["name"], r["arm"]): r for r in csv_rows(prior / "grades.csv")}
    for row in csv_rows(lab / "grades.csv"):
        if row["arm"] in ("guarded", "epoch"):
            assert row == frozen[row["name"], row["arm"]]
    for file in ["decisions.csv", "grades.csv", "comparisons.csv"]:
        (notes / file).write_bytes((lab / file).read_bytes())
    save(
        notes / "hashes.csv",
        [
            {"artifact": f, "sha256": sha(lab / f)}
            for f in [
                "masked.json",
                "selected.json",
                "typed.json",
                "lean.json",
                "cypher.json",
                "coverage.csv",
                "decisions.csv",
                "grades.csv",
                "comparisons.csv",
                *(a + "/packets.json" for a in MAIN),
            ]
        ],
    )


if __name__ == "__main__":
    {"audit": audit, "grades": grades}[sys.argv[1]](*map(Path, sys.argv[2:]))
