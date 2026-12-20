"""Replay historical equivalence calls only in their original order. Freeze that mapping."""

import math
import sys
from contextlib import closing
from pathlib import Path
from statistics import mean

from action_windows_score import coverage
from clauses import csv_rows
from competing_audit import interval
from identity_slots_dates import verify
from measure import save
from operation_router_pack import NAME
from reader import load
from timeline_axes import STUDY, clean
from timeline_axes_clarify import score as fictional
from timeline_axes_graph import MODES
from timeline_axes_search import LIMITS, METHODS

ARMS = (*MODES, "isolated")


def align(env, judge, question, answer):
    original = env["align_with_llm"]
    observed = []

    def capture(**kw):
        pair = original(**kw)
        observed.append(pair)
        return pair

    env["align_with_llm"] = capture
    try:
        raw = env["evaluate_event_ordering"](
            rubric=question["rubric"],
            llm_response=answer,
            probing_question=question["question"],
            model=judge,
        )
    finally:
        env["align_with_llm"] = original
    assert len(observed) == 1
    return raw, *observed[0]


def fixed(env, ref, canon, order):
    assert sorted(order) == list(range(len(canon)))
    original = env["align_with_llm"]
    env["align_with_llm"] = lambda reference, system, llm: (reference, system)
    try:
        val = env["event_ordering_score"](ref, [canon[i] for i in order], "llm", None)[
            "tau_norm"
        ]
    finally:
        env["align_with_llm"] = original
    assert math.isfinite(val)
    return val


def historic(s, notes, lab):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    from answer import payload
    from finish import Cache
    from judge import Judge, tasks
    from judge import load as evaluator

    root = s / "beam-m3-2026-12-17/events"
    env = evaluator(s / "beam-full-2026-12-17/upstream")
    cache = Cache(root)
    orders = csv_rows(lab / "orders.csv")
    decisions = {(r["name"], r["mode"]): r for r in orders}
    chosen = {
        (
            orders[int(r["series"])]["name"],
            orders[int(r["series"])]["mode"],
            int(r["idx"]),
        )
        for r in csv_rows(lab / "pointers.csv")
    }
    retry = csv_rows(lab / "retry-orders.csv")
    for a, b in zip(orders, retry, strict=True):
        if a["mode"] != "qwen" or a["status"] != "invalid":
            assert a == b
        if b["mode"] == "qwen":
            decisions[b["name"], "isolated"] = b
    for r in csv_rows(lab / "retry/pointers.csv"):
        v = retry[int(r["series"])]
        if v["mode"] == "qwen":
            chosen.add((v["name"], "isolated", int(r["idx"])))
    evidence = []
    overlap = []
    previous = {
        (r["split"], int(r["conversation"]), r["category"], int(r["question"])): r
        for r in csv_rows(notes / "beam-m3/events/scores.csv")
    }
    cases = load(lab / "cases.json")
    rows = []
    count = 0
    with closing(cache.conn):
        for folder in sorted((root / "data").glob("*/answers.json")):
            blind = load(folder.parent / "blind.json")
            for loc, i, cat, q, answer in tasks(folder.parent):
                count += 1
                assert (
                    cache.complete(f"{loc.name}-{i:02}-answer", payload(blind[i]))
                    == answer
                )
                name = f"{loc.name}-{i + 1}"
                if name in cases:
                    assert (
                        cases[name]["lines"] == list(map(clean, answer.split("\n")))
                        and cases[name]["q"] == q["question"]
                    )
                if cat != "event_ordering":
                    continue
                raw, ref, canon = align(
                    env, Judge(cache, f"{loc.name}-{i:02}"), q, answer
                )
                assert raw == load(loc / f"{i:02}.json")["evaluation"]
                split, num = loc.name.split("-")
                assert (
                    abs(
                        float(previous[split, int(num), cat, i % 2 + 1]["tau"])
                        - raw["tau_norm"]
                    )
                    < 1e-10
                )
                orig = list(range(len(canon)))
                for m in ARMS:
                    assigned = [j for j in orig if (name, m, j) in chosen]
                    assert len(assigned) == int(decisions[name, m]["assigned"])
                    evidence.append(
                        {
                            "name": name,
                            "method": m,
                            "assigned": len(assigned),
                            "aligned": sum(canon[j] in ref for j in assigned),
                            "status": decisions[name, m]["status"],
                        }
                    )
                values = {"draft": fixed(env, ref, canon, orig)}
                assert values["draft"] == raw["tau_norm"]
                for mode in ARMS:
                    order = list(map(int, decisions[name, mode]["order"].split()))
                    values[mode] = fixed(env, ref, canon, order)
                perfect = sorted(
                    orig,
                    key=lambda j: ref.index(canon[j]) if canon[j] in ref else len(ref),
                )
                values["oracle"] = fixed(env, ref, canon, perfect)
                # Exploratory breakdown of two saved evaluator prompts.
                for aligned in (True, False):
                    credit = [
                        float(v["score"])
                        for item, v in zip(ref, raw["llm_judge_responses"], strict=True)
                        if (item in canon) == aligned
                    ]
                    assert set(credit) <= {0.0, 0.5, 1.0}
                    overlap.append(
                        {
                            "name": name,
                            "aligned": int(aligned),
                            "full": credit.count(1.0),
                            "partial": credit.count(0.5),
                            "zero": credit.count(0.0),
                        }
                    )
                hit = len(set(ref) & set(canon))
                dup = int(len(set(ref)) != len(ref) or len(set(canon)) != len(canon))
                if not dup:
                    assert max(values.values()) <= values["oracle"] + 1e-10
                rows.append(
                    dict(
                        name=name,
                        items=len(ref),
                        lines=len(canon),
                        matched=hit,
                        duplicates=dup,
                        missed=len(ref) - hit,
                        extra=len(canon) - hit,
                        rubric_yes=sum(
                            float(x["score"]) for x in raw["llm_judge_responses"]
                        ),
                        **values,
                    )
                )
    assert count == 2000 and len(rows) == 200
    save(lab / "aligned.csv", rows)
    save(lab / "evidence.csv", evidence)
    save(lab / "overlap.csv", overlap)
    metrics = ["draft", *ARMS, "oracle"]
    results = []
    for part in ("all", "100K", "500K", "1M", "10M"):
        subset = [r for r in rows if part == "all" or r["name"].startswith(part + "-")]
        results.append(
            dict(
                split=part,
                n=len(subset),
                none=sum(r["matched"] == 0 for r in subset),
                full=sum(r["missed"] == 0 for r in subset),
                exact=sum(r["missed"] == r["extra"] == 0 for r in subset),
                **{k: sum(r[k] for r in subset) for k in list(rows[0])[1:8]},
                **{k: round(100 * mean(r[k] for r in subset), 4) for k in metrics},
            )
        )
    save(lab / "ordering.csv", results)
    tests = []
    for before, after in [("draft", m) for m in metrics[1:]] + [
        ("day", "strong"),
        ("strong", "qwen"),
        ("qwen", "isolated"),
    ]:
        x, y = [{r["name"]: r[m] for r in rows} for m in (before, after)]
        tests.append(
            dict(
                before=before,
                after=after,
                delta_pp=round(100 * mean(y[k] - v for k, v in x.items()), 4),
                **interval(x, y),
            )
        )
    save(lab / "ordering-paired.csv", tests)


def run(s, notes, prior, router, windows, lab):
    verify(notes, lab, "seal.csv", STUDY)
    verify(notes, lab, "retry-seal.csv", STUDY)
    verify(notes, router, "seal.csv", NAME)
    verify(notes, router, "dense-seal.csv", NAME)
    fictional(notes, windows, lab)
    historic(s, notes, lab)
    coverage(s, notes, prior, router, lab, {n: METHODS for n in LIMITS}, "terms")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
