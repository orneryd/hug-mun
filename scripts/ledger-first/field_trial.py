"""Replay models against frozen ranks. No source labels or grades are used here."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from client import DB
from field_history import companion, matches, parse, read, snapshot, stream
from field_luna import identity, payload
from frame_dates import canonical, prompt, sparse
from frame_infer import MODEL, body, questions, sources
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from shared_frame import Store, frame, prioritize


def dates(prior, ref, fn, lab, n):
    weighted = Counter(sparse(prior, ref))
    frozen = {
        r["request"]: r["proposal"] for r in csv_rows(fn / "predictions/date-codes.csv")
    }
    counts = defaultdict(Counter)
    for i, (s, r) in enumerate(
        zip(sorted(weighted), csv_rows(lab / "dates.csv"), strict=True)
    ):
        assert r["request"] == identity(payload(s, True)) and int(r["key"]) == i
        expected = canonical(s)
        assert re.fullmatch(r"--\d\d-\d\d", expected)
        for model, code in (
            ("qwen", frozen[digest([MODEL, prompt(s)])]),
            ("luna", r["code"]),
        ):
            c = counts[model]
            c["distinct"] += 1
            c["correct"] += int(code == expected)
            c["with_year"] += int(bool(re.match(r"\d{4}-", code)))
            c["mentions"] += weighted[s]
            c["mentions_correct"] += weighted[s] * int(code == expected)
    save(n / "dates.csv", [dict(model=m, **c) for m, c in counts.items()])


def proposals(items, stage, model, fn, lab):
    path = (lab if model == "luna" else fn / "predictions") / (stage + ".csv")
    for (scope, key, text, x), r in zip(items, csv_rows(path), strict=True):
        h = (
            identity(payload(text, False))
            if model == "luna"
            else digest([MODEL, body(text)])
        )
        assert (scope, key, h) == (r["scope"], r["key"], r["request"])
        code = r["code" if model == "luna" else "frame"]
        whole, _ = frame(scope, text, code, source=x)
        yield key, x, whole, parse(scope, text, code, x)


def prepare(data, tests, counts, stats):
    records = {k: {} for k in ("whole", "first", "full")}
    for key, x, whole, core in data:
        if whole:
            records["whole"][key] = whole | {"uid": key, "turn": x["turn"]}
        if not core:
            continue
        rows = stream(x, core)
        for label, cut in (("first", 1), ("full", len(x["sources"]))):
            result = snapshot(x, core, rows, cut, tests, counts[label])
            if result:
                records[label][key] = result
                stats[label + "_dated"] += int(
                    all(result[f] for f in ("month", "day", "year"))
                )
                stats[label + "_monthday"] += int(
                    bool(result["month"] and result["day"])
                )
    for label, pool in records.items():
        stats[label + "_records"] = len(pool)
    stats["neighbors"] = sum(len(r["quotes"]) > 1 for r in records["full"].values())
    stats["links"] = 0
    stats["visible_links"] = 0
    stats["extra_hits"] = 0
    by_scope = defaultdict(list)
    for x in records["full"].values():
        by_scope[x["scope"]].append(x)
    for pool in by_scope.values():
        stats["links"] += sum(companion(x, pool) is not None for x in pool)
    return records


def choose(store, q, ranked, mode, evidence, stats):
    if not q or not ranked:
        return 0, 0
    pool = store.find(q, ranked, mode == "whole")
    hits = pool
    if mode != "whole":
        hits = [x for x in pool if matches(q, x)]
        if mode == "linked":
            visible = [
                x
                for x in pool
                if all(t in excerpt(evidence, x["turn"]) for t in x["quotes"])
            ]
            for x in visible:
                other = companion(x, pool)
                if other and other in visible:
                    stats["visible_links"] += 1
                    if x not in hits and matches(q, x, other):
                        hits.append(x)
                        stats["extra_hits"] += 1
    turns = {x["turn"] for x in hits}
    return (next(iter(turns)) if len(turns) == 1 else 0), len(turns)


def audit_neighbors(prior, ref, tests):
    counts = Counter()
    for scope, key, _, x in sources(prior, ref):
        if x["method"] != "neighbor":
            continue
        assert x["actor"] == "i" and x["safe"] and x["occurred"] and not x["planned"]
        core = {
            "subject": digest([scope, "narrator"]),
            "verb": x["action"],
            "status": "D",
            "content": [],
            "items": [],
            "others": [],
            "places": [],
            "dates": [],
        }
        log = stream(x, core)
        for cut in (1, 2):
            row = snapshot(x, core, log, cut, tests, Counter())
            counts[f"action_{cut}"] += int(bool(row))
            counts[f"action_day_{cut}"] += int(
                bool(row and row["month"] and row["day"])
            )
            counts[f"action_year_{cut}"] += int(
                bool(row and row["month"] and row["day"] and row["year"])
            )
    return counts


def trial(prior, ref, prev, frames, lab, n):
    fn = ref.parent / "temporal-frames"
    for r in csv_rows(fn / "manifest.csv"):
        if r["file"] == "panel.json":
            assert sha(frames / "panel.json") == r["sha256"]
        if r["file"] in ("date-codes.csv", "queries.csv", "statements.csv"):
            assert sha(fn / "predictions" / r["file"]) == r["sha256"]
    dates(prior, ref, fn, lab, n)
    tests = []
    audit = audit_neighbors(prior, ref, tests)
    save(n / "neighbors.csv", [audit])
    rows = load(frames / "panel.json")
    packets = load(prev / "split/packets.json")
    assert len(rows) == len(packets) == 200
    for row in rows:
        p = packets[row["name"]]
        assert row["reader"] == digest(p) and row["packet"] == digest(p["evidence"])
        assert row["chars"] == len(p["evidence"]) <= 16000
        for side in row["sides"]:
            side["views"] = {
                k: side["views"][k] for k in ("hybrid", "details", "strict")
            }
            side["picks"] = {}
    summaries = []
    coverage = []
    for model in ("qwen", "luna"):
        counts = defaultdict(Counter)
        stats = Counter()
        records = prepare(
            proposals(sources(prior, ref), "statements", model, fn, lab),
            tests,
            counts,
            stats,
        )
        qs = {
            k: (w, c)
            for k, _, w, c in proposals(questions(prev, ref), "queries", model, fn, lab)
        }
        assert len(qs) == 332
        stats["whole_queries"] = sum(bool(w) for w, c in qs.values())
        stats["partial_queries"] = sum(bool(c) for w, c in qs.values())
        for mode, pool in records.items():
            with DB(lab / "ledgerprobe", lab / f"{model}-{mode}.log") as db:
                store = Store(db)
                batch = list(pool.values())
                for i in range(0, len(batch), 100):
                    store.put(batch[i : i + 100])
                assert db.run("MATCH (e:FrameReading) RETURN count(e)") == [[len(pool)]]
                for row in rows:
                    for letter, side in zip("AB", row["sides"], strict=True):
                        ranks = side["views"]["hybrid"]
                        assert len(ranks) <= 24 and len(set(ranks)) == len(ranks)
                        q = qs.get(row["name"] + letter, (None, None))[
                            int(mode != "whole")
                        ]
                        for arm in ("full", "linked") if mode == "full" else (mode,):
                            pick, size = choose(
                                store,
                                q,
                                ranks,
                                arm,
                                packets[row["name"]]["evidence"],
                                stats,
                            )
                            name = model + "_" + arm
                            side["picks"][name] = [pick, size]
                            side["views"][name] = prioritize(ranks, pick)
                            if name == "qwen_whole":
                                assert (
                                    pick == side["strict"]
                                    and side["views"][name] == side["views"]["strict"]
                                )
                            if arm == "full":
                                side["views"][model + "_combined"] = (
                                    side["views"][name]
                                    if pick
                                    else side["views"]["details"]
                                )
        summaries.append(dict(model=model, **stats))
        for stage, c in counts.items():
            for (field, state), num in sorted(c.items()):
                coverage.append(
                    {
                        "model": model,
                        "stage": stage,
                        "field": field,
                        "state": state,
                        "count": num,
                    }
                )
    for i in range(0, len(tests), 2000):
        batch = tests[i : i + 2000]
        assert proof("FieldHistory", batch) == [read(**case) for case in batch]
    print("Lean native", len(tests), audit, summaries, flush=True)
    save(n / "coverage.csv", coverage)
    save(n / "ingest.csv", summaries)
    (lab / "predictions.json").write_text(json.dumps(rows))
    save(
        n / "manifest.csv",
        [
            {"file": name, "sha256": sha(lab / name)}
            for name in (
                "dates.csv",
                "statements.csv",
                "queries.csv",
                "predictions.json",
            )
        ],
    )


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:]))
