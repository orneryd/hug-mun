"""Post-lock evaluator. Retrieval and parsing never read the keys."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from clauses import csv_rows
from dual_pack import sources
from identity_slots_dates import verify
from joint_assignment import greedy
from measure import files, group_sources, save, unpack
from pair_alignment import data
from reader import load
from role_match import METHODS
from role_match_boost import DIRECT, EXTRA
from role_match_inputs import STUDY

RANKERS = METHODS + EXTRA
QUERIES = RANKERS + (DIRECT,)
COMPARE = (
    ("lexical", "roles"),
    ("lemma", "roles"),
    ("roles", "cautious"),
    ("lexical", "lemma"),
    ("lexical", "small"),
    ("lexical", "prior"),
    ("lexical", "near"),
    ("small", "prior"),
    ("prior", "near"),
)
from selective_open import STUDY as PREV
from selective_open_graph import unpack_packet
from selective_open_score import paired
from selective_open_witness import controls, witnesses
from timeline_axes_search import LIMITS


def other_sets(notes, out):
    expected = {
        r["case"]: int(r["answer"])
        for r in csv_rows(notes / STUDY / "contrast-key.csv")
    }
    synthetic = csv_rows(out / "contrasts-run.csv")
    results = []
    for method in METHODS:
        counts = Counter()
        for r in synthetic:
            pick = int(r[method])
            key = expected[r["case"]]
            counts[
                ("hit" if key else "withheld")
                if pick == key
                else "miss"
                if pick == 0
                else "wrong"
            ] += 1
        results.append(
            {
                "method": method,
                **{k: counts[k] for k in ("hit", "withheld", "wrong", "miss")},
            }
        )
    assert len(synthetic) == len(expected) == 20
    save(out / "contrast-scores.csv", results)
    report_scores(notes, out, "reports-expanded.csv", RANKERS)


def report_scores(notes, out, filename, rankers):
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    times = {
        r["id"]: int(r["received"])
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    reports = csv_rows(out / filename)
    result = []
    for stage in ("arrival", "final"):
        rows = [r for r in reports if r["stage"] == stage]
        assert {r["report"] for r in rows} == set(truth) and len(rows) == 18
        for m in ("vehicle", "history", *rankers, *(m + "_safe" for m in rankers)):
            counts = Counter()
            possible = 0
            for r in rows:
                i = r["report"]
                available = {k for k in truth if k != i and times[k] <= int(r["cut"])}
                assert len(available) == int(r["available"])
                possible += int(
                    m == "vehicle" or any(truth[j] == truth[i] for j in available)
                )
                prediction = r[m]
                if not prediction:
                    counts["none"] += 1
                elif prediction == "U":
                    counts["ambiguous"] += 1
                elif prediction == "X":
                    counts["conflict"] += 1
                else:
                    if m != "vehicle":
                        assert prediction in available
                        prediction = truth[prediction]
                    counts["right" if prediction == truth[i] else "wrong"] += 1
            result.append(
                {
                    "stage": stage,
                    "method": m,
                    "possible": possible,
                    **{
                        k: counts[k]
                        for k in ("right", "wrong", "ambiguous", "none", "conflict")
                    },
                }
            )
    save(out / "reports.csv", result)


def citation(picks, groups, ref, bits, limit):
    if len(groups) != len(ref):
        return 0, 0
    n = len(ref)
    mapping = greedy(
        [[j for j in range(n) if bits[i * n + j] == "1"] for i in range(len(picks))]
    )
    hit = 0
    for i, j in mapping.items():
        addresses = {f"u{t}" for t, _ in picks[i][:limit]}
        hit += any(a and addresses.issuperset(a) for a in groups[j])
    return hit, len(mapping)


def aggregate(rows, suite, out, rankers, queries, comparisons):
    totals = []
    deltas = []
    cats = []
    for n in LIMITS:
        for limit in (1, 3):
            group = [r for r in rows if r["width"] == n and r["limit"] == limit]
            for m in rankers:
                part = [r for r in group if r["method"] == m]
                assert len(part) == 200 and sum(r["paired"] for r in part) == 621
                totals.append(
                    {
                        "width": n,
                        "limit": limit,
                        "method": m,
                        **{
                            k: sum(x[k] for x in part)
                            for k in (
                                "lines",
                                "assigned",
                                "targets",
                                "best",
                                "rotated",
                                "other",
                                "eligible",
                                "matched",
                                "cited",
                                "linked",
                            )
                        },
                    }
                )
            for a, b in comparisons:
                for num, den in (
                    ("linked", "eligible"),
                    ("cited", "eligible"),
                    ("best", "targets"),
                    ("rotated", "other"),
                ):
                    deltas.append(
                        {"width": n, "limit": limit, **paired(group, a, b, num, den)}
                    )
        all_rows = [r for r in suite if r["width"] == n]
        assert len(all_rows) == 2000
        valid = [r for r in all_rows if r["status"] == "valid"]
        assert len(valid) == 1444
        for cat in ["all", *sorted({r["category"] for r in all_rows})]:
            part = [r for r in valid if cat in ("all", r["category"])]
            for m in queries:
                cats.append(
                    {
                        "category": cat,
                        "width": n,
                        "method": m,
                        "valid": len(part),
                        "targets": sum(r["refs"] for r in part),
                        "hits": sum(r[m] for r in part),
                        "any": sum(r[m] > 0 for r in part),
                        "complete": sum(r[m] == r["refs"] for r in part),
                    }
                )
        expanded = [
            {"name": r["name"], "method": m, "hits": r[m], "refs": r["refs"]}
            for r in valid
            for m in queries
        ]
        for a, b in comparisons + ((rankers[0], DIRECT),):
            deltas.append(
                {"width": n, "limit": 3, **paired(expanded, a, b, "hits", "refs")}
            )
    save(out / "summary.csv", totals)
    save(out / "paired.csv", deltas)
    save(out / "suite.csv", cats)


def score(s, notes, base, packets, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, packets, "seal.csv", PREV)
    verify(notes, out, "extra-seal.csv", STUDY)
    other_sets(notes, out)
    picks = load(out / "choices.json")
    extra = load(out / "extra.json")
    expected = {
        (r["name"], int(r["width"]), int(r["limit"])): r
        for r in csv_rows(notes / PREV / "witnesses.csv")
        if r["method"] == "uncertain"
    }
    evaluate(
        s, notes, base, packets, out, picks, extra, expected, RANKERS, QUERIES, COMPARE
    )


def records(s, base, packets):
    src = s / "beam-full-2026-12-17/sources"
    edits = 0
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            file = scope + ".json"
            bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
            parts = load(packets / "packets" / file)
            corrected = load(base / "corrected" / scope / "rubrics.json")
            turns = list(unpack(raw["chat"]))
            index = defaultdict(list)
            for z, t in enumerate(turns, 1):
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(z))
            tasks = [
                (cat, q, alt)
                for cat, questions in ast.literal_eval(raw["probing_questions"]).items()
                for q, alt in zip(questions, corrected[cat], strict=True)
            ]
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            for i, ((cat, q, alt), item) in enumerate(
                zip(tasks, blind, strict=True), 1
            ):
                name = f"{scope}-{i}"
                assert q["question"] == item["question"] == alt["question"]
                edits += q["rubric"] != alt["rubric"]
                status, refs = sources(q.get("source_chat_ids"), index)
                for n in LIMITS:
                    key = f"{name}_{n}"
                    if cat == "event_ordering":
                        assert q["rubric"] == alt["rubric"]
                        groups = group_sources(q, turns)
                    else:
                        groups = None
                    yield (
                        name,
                        cat,
                        n,
                        status,
                        refs,
                        bank,
                        parts[key],
                        groups,
                        q["rubric"],
                    )
    assert edits == 3


def rotated_references(s):
    _, items = data(s)
    return {
        k: items[(j + 2) % len(items)][1]["rubric"] for j, (k, _, _) in enumerate(items)
    }


def evaluate(
    s,
    notes,
    base,
    packets,
    out,
    picks,
    extra,
    expected,
    rankers,
    queries,
    comparisons,
    *,
    graph_methods=(),
    audit=None,
):
    _, matrices = controls(notes, packets)
    rotated = rotated_references(s)
    results = []
    coverage = []
    for name, cat, n, status, refs, bank, packet, groups, ref in records(
        s, base, packets
    ):
        key = f"{name}_{n}"
        choices = (
            picks.pop(key) | extra.pop(key) if extra is not None else picks.pop(key)
        )
        record = {
            "name": name,
            "category": cat,
            "width": n,
            "status": status,
            "refs": len(refs),
        }
        for m in queries:
            addresses = {f"u{t}" for t, _ in choices[m][0]}
            if m in graph_methods:
                assert addresses <= bank.keys()
            else:
                assert addresses <= packet["ptr"].keys()
            record[m] = len(addresses & refs)
        coverage.append(record)
        if cat != "event_ordering":
            continue
        _, material = unpack_packet(bank, packet, "uncertain")
        if audit is not None:
            audit(key, choices, bank, material, groups, ref, matrices[name])
        for m in rankers:
            selected = choices[m][1:]
            for row in witnesses(
                bank if m in graph_methods else material,
                selected,
                groups,
                ref,
                rotated[name],
                matrices[name],
            ):
                if m == rankers[0]:
                    old = expected.pop((name, n, row["limit"]))
                    assert all(int(old[k]) == v for k, v in row.items())
                cited, matched = citation(
                    selected, groups, ref, matrices[name], row["limit"]
                )
                assert row["linked"] <= cited <= matched
                results.append(
                    {
                        "name": name,
                        "width": n,
                        "method": m,
                        **row,
                        "cited": cited,
                        "matched": matched,
                    }
                )
    assert (
        not expected
        and not picks
        and not extra
        and len(results) == 800 * len(rankers)
        and len(coverage) == 4000
    )
    save(out / "ordering.csv", results)
    save(out / "coverage.csv", coverage)
    aggregate(results, coverage, out, rankers, queries, comparisons)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
