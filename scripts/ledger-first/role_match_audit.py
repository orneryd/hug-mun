"""How much information survives the packet? Scoring only, no selection changes."""

import ast
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import pyarrow.parquet as pq
from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs, worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import files, group_sources, save, unpack
from reader import load
from role_match import compare
from role_match_boost import separate
from role_match_graph import read_cache
from role_match_inputs import STUDY
from selective_open import STUDY as PREV
from selective_open_graph import unpack_packet
from timeline_axes import keywords


def required(notes, base, windows, out):
    items, spec, roads, rows = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], rows[i]["text"])
    bad = conflicts(items, roads, base, out)
    last = max(
        [x[-1] for x in spec["anchors"]] + [r["received"] for r in items.values()]
    )
    paths = list(worlds(domains(items, spec["anchors"], roads, last), bad, 0))
    ids = sorted(items)
    tags = {v: tag for v, tag, _, _, _ in spec["anchors"]}
    _, _, _, tests = separate(paths, ids, tags)
    identities = sorted({tuple(w[i][0] for i in ids) for w in paths})
    diff = []
    hits = []
    for a, b in combinations(identities, 2):
        x, y = dict(zip(ids, a, strict=True)), dict(zip(ids, b, strict=True))
        diff.append([i for i in ids if x[i] != y[i]])
        hits.append([i for i, j in tests if tags[x[i]][j] != tags[y[i]][j]])
        assert set(hits[-1]) <= set(diff[-1])
    (out / "minimum.jsonl").write_text(
        "".join(json.dumps(x) + "\n" for x in (diff, hits, [i for i, _ in tests]))
    )
    save(
        out / "necessity.csv",
        [
            {
                "report": rows[i]["id"],
                "identities": len({x[i][0] for x in paths}),
                "position": j + 1,
                "sole_difference": diff.count([i]),
                "distinguished": sum(i in row for row in hits),
            }
            for i, j in tests
        ],
    )


def audit(s, notes, base, axes, packets, windows, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, out, "extra-seal.csv", STUDY)
    required(notes, base, windows, out)
    labels = defaultdict(list)
    for r in csv_rows(notes / PREV / "trace.csv"):
        if r["method"] == "uncertain":
            labels[r["name"], int(r["width"])].append(r)
    parsed = read_cache(out)
    cases = load(axes / "cases.json")
    results = []
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            file = scope + ".json"
            turns = list(unpack(raw["chat"]))
            bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
            parts = load(packets / "packets" / file)
            tasks = [
                q
                for questions in ast.literal_eval(raw["probing_questions"]).values()
                for q in questions
            ]
            for num, q in enumerate(tasks, 1):
                name = f"{scope}-{num}"
                for n in (192, 384):
                    if (name, n) not in labels:
                        continue
                    groups = group_sources(q, turns)
                    _, mat = unpack_packet(bank, parts[f"{name}_{n}"], "uncertain")
                    for r in labels.pop((name, n)):
                        i, j = int(r["line"]), int(r["target"])
                        query = parsed[cases[name]["lines"][i]][1]
                        wanted = keywords(q["rubric"][j])
                        evidence = set()
                        flags = defaultdict(set)
                        for k in {k for option in groups[j] for k in option}:
                            for _, _, body in mat.get(k, []):
                                if len(keywords(body) & wanted) < 2:
                                    continue
                                evidence.add(k)
                                for b in parsed[body][1]:
                                    flags["parsed"].add(k)
                                    for a in query:
                                        if a[1] != b[1]:
                                            continue
                                        flags["action"].add(k)
                                        bonus, blocked, qualified = compare(a, b, True)
                                        if bonus:
                                            flags["argument"].add(k)
                                        if a[0] and a[2] and a[:3] == b[:3]:
                                            flags["both"].add(k)
                                        if bonus and not blocked:
                                            flags["safe"].add(k)
                                        if qualified:
                                            flags["full"].add(k)

                        def covered(values, options=groups[j]):
                            return int(any(o and values.issuperset(o) for o in options))

                        assert covered(evidence) == int(r["visible"])
                        results.append(
                            {
                                "name": name,
                                "width": n,
                                "line": i,
                                "visible": covered(evidence),
                                "draft": int(bool(query)),
                                "actors": int(any(f[0] for f in query)),
                                "objects": int(any(f[2] for f in query)),
                                **{
                                    k: covered(flags[k])
                                    for k in (
                                        "parsed",
                                        "action",
                                        "argument",
                                        "both",
                                        "safe",
                                        "full",
                                    )
                                },
                            }
                        )
    assert len(results) == 620 and not labels
    save(out / "fields.csv", results)
    counts = []
    for n in (192, 384):
        for subset in ("all", "visible"):
            c = Counter()
            for r in results:
                if r["width"] == n and (subset == "all" or r["visible"]):
                    c.update(
                        {
                            k: v
                            for k, v in r.items()
                            if k not in ("name", "line", "width")
                        }
                    )
                    c["lines"] += 1
            counts.append({"width": n, "subset": subset, **c})
    save(out / "funnel.csv", counts)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
