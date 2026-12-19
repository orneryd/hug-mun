"""Reference-only pass. Score the exact same contexts under both rubric views."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import reference
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from parallel_score import hit
from parallel_search import passage
from qualified_follow import expanded
from reader import digest, load
from requery import cost
from resolve_audit import labels


def police(notes, out):
    key = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    tally = defaultdict(Counter)
    for r in csv_rows(out / "reports.csv"):
        target = key[r["report"]]
        if target["origin"] != r["report"]:
            continue
        c = tally[r["arm"], r["cut"]]
        c["reports"] += 1
        c["with_links"] += int(r["links"]) > 0
        c["true_in_pool"] += target["entity"] in r["options"].split()
        if r["answer"]:
            c["correct" if r["answer"] == target["entity"] else "wrong"] += 1
        else:
            c["withheld"] += 1
            c[r["reason"]] += 1
    fields = [
        "reports",
        "with_links",
        "true_in_pool",
        "correct",
        "wrong",
        "withheld",
        "ambiguous",
        "conflict",
        "unknown",
    ]
    assert len(tally) == 4 and all(c["reports"] == 18 for c in tally.values())
    save(
        out / "dispatch.csv",
        [
            {"arm": a, "cut": cut, **{k: c[k] for k in fields}}
            for (a, cut), c in tally.items()
        ],
    )


def score(s, notes, out, prior, arms):
    root = s / "beam-full-2026-12-17"
    targets = {n: (g, reference(q)) for n, q, _, g in labels(root) if g}
    earlier = csv_rows(prior / "prior/amended/output/pairs.csv")
    partial = {r["name"] for r in earlier if r["both_years"] == "0"}
    qualified = {r["name"] for r in earlier}
    assert len(partial) == 19 and len(qualified) == 29 and len(targets) == 195
    history = defaultdict(Counter)
    for r in csv_rows(out / "endpoints.csv"):
        for split in ("all", "partial" if r["name"] in partial else "remaining"):
            c = history[r["arm"], split]
            c["questions_x2"] += 1
            c["selected"] += int(r["slot"]) > 0
            c["seeded"] += int(r["seed"]) > 0
            c["missing"] += int(r["missing"])
            c["available"] += int(r["same_day_index"]) > 0
            c["retained"] += int(r["same_day_kept"]) > 0
            c["filled"] += int(r["filled"])
            c["ambiguous"] += int(r["matches"]) > 1
            c["ready"] += int(r["ready"])
    save(
        out / "years.csv",
        [{"arm": a, "split": sp, **c} for (a, sp), c in history.items()],
    )
    stats = defaultdict(Counter)
    scores = defaultdict(Counter)
    paired = defaultdict(dict)
    details = []
    last = None
    for r, p in zip(
        csv_rows(out / "retrieval.csv"), csv_rows(out / "answers.csv"), strict=True
    ):
        name, arm = r["name"], r["arm"]
        assert (name, arm) == (p["name"], p["arm"])
        scope, num = name.rsplit("-", 1)
        if scope != last:
            last = scope
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
        v = {t: passage(raw[t]) for t in map(int, r["turns"].split())}
        assert digest(list(v.values())) == r["context"]
        assert (
            sum(cost(t, text) for t, text in v.items())
            == int(r["chars"])
            <= int(r["budget"])
            <= 16000
        )
        assert len(v) == int(r["count"]) <= 24
        c = stats[arm]
        c["panel"] += 1
        c["changed"] += int(r["in"]) > 0
        for k in ("in", "out", "chars", "count"):
            c[k] += int(r[k])
        if name in targets:
            g = hit(v, *targets[name])
            c["mapped"] += 1
            for k in ("sources", "both", "date_hits", "both_dates"):
                c[k] += g[k]
                if k in ("both", "both_dates"):
                    paired[arm, k][name] = g[k]
            details.append({"name": name, "arm": arm, **g})
        for view, path in (
            ("original", root / "data"),
            ("corrected-v1", prior / "prior/prior/prior/prior/corrected"),
        ):
            text = load(path / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            for mode, parse in [("strict", days), ("expanded", expanded)]:
                gold = parse(text)
                sent = bool(p["days"])
                t = scores[arm, view, mode]
                t["outside"] += gold is None and sent
                if gold is None:
                    continue
                t["labels"] += 1
                right = sent and int(p["days"]) == gold
                t["right"] += right
                t["supported"] += (
                    right
                    and name in qualified
                    and paired[arm, "both_dates"].get(name) == 1
                )
                t["wrong"] += sent and not right
                t["withheld"] += not sent
    assert len(stats) == len(arms) and all(
        c["panel"] == 200 and c["mapped"] == 195 for c in stats.values()
    )
    assert all(
        c["labels"] == (121 if mode == "strict" else 150)
        for (_, _, mode), c in scores.items()
    )
    base = stats["first"]
    assert (base["sources"], base["both"], base["date_hits"], base["both_dates"]) == (
        364,
        173,
        282,
        122,
    )
    save(out / "summary.csv", [{"arm": a, **c} for a, c in stats.items()])
    save(
        out / "calendar.csv",
        [
            {"arm": a, "view": v, "mode": mode, **t}
            for (a, v, mode), t in scores.items()
        ],
    )
    save(out / "hits.csv", details)
    save(
        out / "paired.csv",
        [
            {"from": a, "to": b, "measure": k, **interval(paired[a, k], paired[b, k])}
            for i, a in enumerate(arms)
            for b in arms[i + 1 :]
            for k in ("both", "both_dates")
        ],
    )


def seal(notes, out, folder):
    assert sha(out / "frozen.csv") == sha(
        notes / "temporal-requery" / folder / "frozen.csv"
    )
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]


if __name__ == "__main__":
    assert sys.argv[5:] in ([], ["--protect"])
    s, notes, lab, prior = map(Path, sys.argv[1:5])
    out = lab / "output"
    seal(notes, out, "protected" if sys.argv[5:] else "results")
    police(notes, out)
    score(s, notes, out, prior, ("first", "question", "event"))
