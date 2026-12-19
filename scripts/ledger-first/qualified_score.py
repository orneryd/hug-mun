"""Score only sealed outputs, with previous pair membership defined after prediction."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from fact_times_score import police
from hint_duration import days
from measure import save, sha
from reader import load
from resolve_audit import labels


def run(s, notes, lab, prior):
    out = lab / "output"
    study = notes / "temporal-qualified/results"
    assert (out / "frozen.csv").read_bytes() == (study / "frozen.csv").read_bytes()
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    police(notes, out)
    for k in ("dispatch", "lag"):
        assert (out / (k + ".csv")).read_bytes() == (
            prior / "amended/output" / (k + ".csv")
        ).read_bytes()
    root = s / "beam-full-2026-12-17"
    targets = {n: (g, reference(q)) for n, q, _, g in labels(root) if g}
    dates = {
        int(r["slot"]): [int(r[k]) for k in ("year", "month", "day")]
        for r in csv_rows(prior / "prior/prior/follow/dates.csv")
    }
    old = {r["name"]: r for r in csv_rows(prior / "prior/output/plain.csv")}
    pairs = {r["name"]: r for r in csv_rows(prior / "amended/output/pairs.csv")}
    group = {
        n: (
            "remaining"
            if n not in pairs or pairs[n]["issued"] == "1"
            else "nine"
            if pairs[n]["both_years"] == "1"
            else "partial"
        )
        for n in old
    }
    assert Counter(group.values()) == {"nine": 9, "partial": 19, "remaining": 172}
    points = Counter()
    for n, (g, refs) in targets.items():
        hits = []
        for i, k in enumerate("ab"):
            slot = int(old[n][k + "_slot"])
            hit = bool(slot and int(old[n][k]) in g[i])
            points["sources"] += hit
            hits.append(hit and compatible(dates[slot], refs[i]))
        points["dated"] += sum(hits)
        points["pairs"] += all(hits)
        points["source_pairs"] += all(
            int(old[n][k + "_slot"]) and int(old[n][k]) in g[i]
            for i, k in enumerate("ab")
        )
        assert all(hits) == (n in pairs)
    assert len(targets) == 195 and points == {
        "sources": 123,
        "dated": 109,
        "pairs": 29,
        "source_pairs": 32,
    }
    tally = defaultdict(Counter)
    wins = defaultdict(dict)
    issued = []
    for r in csv_rows(out / "predictions.csv"):
        n, arm = r["name"], r["arm"]
        scope, num = n.rsplit("-", 1)
        sent = r["days"] != ""
        for view, data in (
            ("original", root / "data"),
            ("corrected-v1", prior / "prior/prior/prior/corrected"),
        ):
            expected = days(
                load(data / scope / "rubrics.json")["temporal_reasoning"][int(num) - 1][
                    "rubric"
                ][0]
            )
            equal = sent and expected is not None and int(r["days"]) == expected
            if sent:
                issued.append(
                    {
                        "name": n,
                        "arm": arm,
                        "view": view,
                        "days": r["days"],
                        "exact": int(equal) if expected is not None else "NA",
                        "mapped_pair": int(n in pairs),
                    }
                )
            for split in ("all", group[n]):
                c = tally[arm, view, split]
                c["questions"] += 1
                c["mapped"] += n in targets
                c["ready"] += int(r["a"]) + int(r["b"])
                if expected is None:
                    c["unscored_issued"] += sent
                    continue
                c["labels"] += 1
                c["correct"] += equal
                c["both_dates_correct"] += equal and n in pairs
                c["wrong"] += sent and not equal
                c["withheld"] += not sent
                if split == "all":
                    wins[arm, view][n] = int(equal and n in pairs)
    assert all(len(v) == 121 for v in wins.values()) and len(wins) == 10
    fields = [
        "questions",
        "mapped",
        "ready",
        "labels",
        "correct",
        "both_dates_correct",
        "wrong",
        "withheld",
        "unscored_issued",
    ]
    save(
        out / "scores.csv",
        [
            {"arm": a, "view": v, "split": sp, **{k: c[k] for k in fields}}
            for (a, v, sp), c in tally.items()
        ],
    )
    save(out / "issued.csv", issued)
    save(
        out / "paired.csv",
        [
            {"view": v, "arm": a, **interval(wins["baseline", v], w)}
            for (a, v), w in wins.items()
            if a != "baseline"
        ],
    )
    funnel = defaultdict(Counter)
    for r in csv_rows(out / "audit.csv"):
        for split in ("all", group[r["name"]]):
            c = funnel[split]
            c["slots"] += 1
            if r["stated"] == "0":
                c["missing"] += 1
                for k in ("same_day", "keyed", "witnesses", "filled"):
                    c[k] += int(r[k]) > 0
            for k in ("conditional", "retained", "linked", "bound"):
                c[k] += int(r[k])
    cols = [
        "slots",
        "missing",
        "same_day",
        "keyed",
        "witnesses",
        "filled",
        "conditional",
        "retained",
        "linked",
        "bound",
    ]
    save(
        out / "funnel.csv",
        [{"split": a, **{k: c[k] for k in cols}} for a, c in funnel.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
