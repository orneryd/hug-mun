"""Open citations after sealing. Score selected passages and their original sources."""

import ast
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
from clauses import csv_rows
from discover import save, sha
from dual_pack import sources
from intact_score import paired
from measure import documents, files, unpack
from packet import bank_for, checks
from repeated_content import reference, words
from span_read import bag
from statement import VIEWS


def slices(row, mode, docs, refs):
    keys = row["chosen"][mode]
    if not keys:
        return set(), set(), 0
    idx = row["links"].index(keys)
    addr = row["spans"][VIEWS[mode]][idx]
    visible = set()
    original = set()
    size = 0
    for j, k in enumerate(keys):
        lo, hi = addr[2 * j : 2 * j + 2]
        body = docs[k][2][:2200]
        assert 0 <= lo < hi <= len(body)
        size += hi - lo
        if k in refs:
            visible.update(bag(body[lo:hi]))
            original.update(bag(body))
    return visible, original, size


def evidence(s, notes, out, pub):
    prior = {r["name"]: r for r in csv_rows(notes / "claim-paths/rrf/pairs.csv")}
    scores = {r["name"]: r for r in csv_rows(pub / "pairs.csv")}
    assert len(prior) == 180 and scores.keys() == prior.keys()
    seals = {r["scope"]: r["sha256"] for r in csv_rows(pub / "seal.csv")}
    graphs, _ = checks(notes)
    src = s / "beam-full-2026-12-17/sources"
    observations = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for block in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = block.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            idx = defaultdict(list)
            turns = list(unpack(raw["chat"]))
            docs = documents(turns)
            for i, t in enumerate(turns, 1):
                idx[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
            file = out / "rank" / (scope + ".json")
            assert sha(file) == seals.pop(scope)
            tasks = [
                (cat, q)
                for cat, qs in ast.literal_eval(raw["probing_questions"]).items()
                for q in qs
            ]
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            alt = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            for j, ((cat, q), r) in enumerate(
                zip(tasks, json.loads(file.read_text()), strict=True), 1
            ):
                key = f"{scope}-{j}"
                status, refs = sources(q.get("source_chat_ids"), idx)
                if status != "valid":
                    continue
                (other,) = [t for t in alt[cat] if t["question"] == q["question"]]
                available = words(bank, refs)
                for version, label in (("original", q), ("corrected", other)):
                    target = (
                        reference(label["rubric"]) - bag(q["question"])
                    ) & available
                    if not target:
                        continue
                    numeric = {term for term in target if term.isdigit()}
                    row = {
                        "name": key,
                        "version": version,
                        "category": cat,
                        "target": len(target),
                        "numbers": len(numeric),
                    }
                    for m, v in VIEWS.items():
                        visible, original, chars = slices(r, m, docs, refs)
                        row[v + "_chars"] = chars
                        row[v + "_local"] = len(visible & target)
                        row[v + "_expanded"] = len(original & target)
                        row[v + "_digits"] = len(visible & numeric)
                        row[v + "_expanded_digits"] = len(original & numeric)
                    observations.append(row)
    assert not seals
    save(out / "excerpt-counts.csv", observations)
    totals = []
    for version in ("original", "corrected"):
        for cohort in ("all", "knowledge_update"):
            rows = [
                r
                for r in observations
                if r["version"] == version
                and (cohort == "all" or r["category"] == cohort)
            ]
            for v in VIEWS.values():
                totals.append(
                    {
                        "version": version,
                        "population": cohort,
                        "method": v,
                        "cases": len(rows),
                        "mean_chars": mean(r[v + "_chars"] for r in rows),
                        "mean_local": mean(r[v + "_local"] / r["target"] for r in rows),
                        "mean_expanded": mean(
                            r[v + "_expanded"] / r["target"] for r in rows
                        ),
                        "digit_targets": sum(r["numbers"] for r in rows),
                        "local_digits": sum(r[v + "_digits"] for r in rows),
                        "expanded_digits": sum(r[v + "_expanded_digits"] for r in rows),
                    }
                )
    save(out / "excerpt-summary.csv", totals)

    comparisons = []
    for m, v in VIEWS.items():
        for label, base in [
            ("report", scores),
            ("previous", prior),
            ("ordinary", scores),
        ]:
            field = {"report": "Recent_2", "previous": "Joint_2", "ordinary": "Flat_2"}[
                label
            ]
            pairs = {
                k: (int(base[k][field]), int(r[m + "_2"])) for k, r in scores.items()
            }
            comparisons.append(
                {
                    "method": v,
                    "baseline": label,
                    "before": sum(a for a, b in pairs.values()),
                    "after": sum(b for a, b in pairs.values()),
                    **paired(pairs),
                }
            )
    save(out / "comparisons.csv", comparisons)
    groups = []
    for label in ("unlinked", "missed", "hit"):
        subset = [
            k
            for k, r in prior.items()
            if (
                "unlinked"
                if not int(r["link"])
                else "missed"
                if not int(r["Joint_2"])
                else "hit"
            )
            == label
        ]
        assert len(subset) == {"unlinked": 74, "missed": 43, "hit": 63}[label]
        groups.append(
            {
                "previous": label,
                "n": len(subset),
                **{
                    v: sum(int(scores[k][m + "_2"]) for k in subset)
                    for m, v in VIEWS.items()
                },
            }
        )
    save(out / "prior.csv", groups)


if __name__ == "__main__":
    evidence(*map(Path, sys.argv[1:]))
