"""Check every prior packet and inspect claims independently of BEAM grades."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import NOTES, csv_rows
from context_audit import audit
from measure import save, sha
from reader import load
from relation_graph import CAUSE, CO, DIRECTED, RESULT
from relation_read import VARIANTS, inputs, retrieve


def inspect(work, out):
    old = {r["id"]: r for r in csv_rows(NOTES / "chain-context" / "links.csv")}
    rows = []
    stores = []
    samples = defaultdict(dict)
    unique = defaultdict(set)
    for folder in sorted((work / "db" / "stores").iterdir()):
        key = folder.name
        seal = load(folder / "sealed.json")
        pairs = load(work / "candidates" / (key + ".json"))
        edges = load(folder / "links.json")
        counts = Counter()
        for p, r in zip(pairs["pairs"], edges, strict=True):
            assert p["id"] == r["id"]
            previous = ""
            if r["matched"]:
                baseline = old.pop(r["id"])
                assert baseline["key"] == key and baseline["context"] == r["vote"]
                previous = baseline["context_link"]
            kinds = r["types"].split("|") if r["types"] else []
            counts.update(kinds)
            texts = (p["a"]["text"], p["b"]["text"])
            for kind in kinds:
                unique[kind].add(texts)
            if previous == "C" and CAUSE in kinds:
                unique["retained_cause"].add(texts)
            for kind in set(kinds) - {CO}:
                samples[kind][p["id"]] = [p["a"]["text"], p["b"]["text"]]
            rows.append({"key": key, "previous": previous, **r})
        assert all(seal["counts"].get(k, 0) == counts[k] for k in (CO, *DIRECTED))
        stores.append(
            {
                "key": key,
                "adjacent": pairs["adjacent"],
                "screened": len(edges),
                **{k: counts[k] for k in (CO, *DIRECTED)},
                "graph": seal["graph"],
                "paths": sha(folder / "paths.json"),
            }
        )
    assert len(stores) == 100 and not old
    save(out / "stores.csv", stores)
    save(out / "links.csv", rows)
    (work / "sample.json").write_text(
        json.dumps(
            {
                kind: {k: m[k] for k in sorted(m)[:8]}
                for kind, m in sorted(samples.items())
            }
        )
    )
    stats = {}
    for group in ("matched", "additional", "all"):
        sample = [
            r for r in rows if group == "all" or r["matched"] == (group == "matched")
        ]
        stats[group] = {
            "pairs": len(sample),
            "veto": sum(r["apart"] for r in sample),
            **{
                kind: sum(kind in r["types"].split("|") for r in sample)
                for kind in (CO, *DIRECTED)
            },
        }
    stats["distinct_exact_text_pairs"] = {k: len(v) for k, v in unique.items()}
    original = [r for r in rows if r["previous"] == "C"]
    stats["prior_cause"] = {
        "n": len(original),
        "retained": sum(CAUSE in r["types"] for r in original),
        "co_only": sum(r["types"] == CO for r in original),
    }
    stats["prior_outcome"] = {
        k: sum(r["previous"] == k and RESULT in r["types"] for r in rows)
        for k in "SFPZ"
    }
    (out / "inventory.json").write_text(json.dumps(stats, indent=2) + "\n")


def score(
    mode,
    work,
    root,
    dual,
    chain,
    alias,
    prior,
    frames,
    oc,
    beam,
    out,
    *,
    controls=NOTES / "chain-context",
    trials=None,
    paired=(),
    load_graph=inputs,
    select_arms=retrieve,
):
    comparisons = trials or [
        (a + s, "context" + s) for a in VARIANTS for s in ("", "_history")
    ]
    audit(
        work,
        root,
        dual,
        chain,
        alias,
        prior,
        frames,
        oc,
        beam,
        work,
        mode,
        load_graph=load_graph,
        select_arms=select_arms,
        comparisons=[*comparisons, *paired],
    )

    def key(r):
        return (r["key"], r["index"], r["arm"])

    original = {key(r): r for r in csv_rows(controls / (mode + ".csv"))}
    records = csv_rows(work / (mode + ".csv"))
    deltas = []
    summary = []
    for arm, ref in comparisons:
        items = [r for r in records if r["arm"] == arm]
        changed = 0
        for r in items:
            before = original[r["key"], r["index"], ref]
            if r["evidence_sha"] != before["evidence_sha"]:
                changed += 1
                deltas.append(r)
        summary.append(
            {
                "arm": arm,
                "baseline": ref,
                "packets": len(items),
                "changed": changed,
                "cited": sum(
                    int(r["hit"])
                    for r in items
                    if r["task"] == "event_ordering" and r["status"] == "valid"
                ),
                "visible": sum(
                    int(r["visible"] or 0)
                    for r in items
                    if r["task"] == "knowledge_update" and r["status"] == "valid"
                ),
            }
        )
    assert len(records) == len(original) + len(comparisons) * len(items)
    for r in records:
        if key(r) in original:
            assert r == original.pop(key(r))
    assert not original
    save(out / (mode + ".csv"), summary)
    if deltas:
        save(out / (mode + "-changes.csv"), deltas)
    if mode == "coverage":
        (out / "intervals.json").write_bytes((work / "coverage.json").read_bytes())


if __name__ == "__main__":
    files = list(map(Path, sys.argv[2:]))
    if sys.argv[1] == "inspect":
        inspect(*files)
    else:
        score(sys.argv[1], *files)
