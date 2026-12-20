"""Compare a clock fragment with reassembly of all clauses from one fictional report."""

import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, consensus, domains, inputs, summarize
from agreement_routes import decode
from clauses import csv_rows
from identity_slots_dates import verify
from line_evidence import LIMIT, STUDY
from measure import save
from operation_router_more import order
from operation_router_trial import compare
from reader import load

CLOCK = re.compile(
    r"\b(?:\d{1,2}:\d{2}|(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+minutes? (?:back|ago))\b",
    re.IGNORECASE,
)


def anchor(parts, place, places):
    choices = [
        x
        for x in parts
        if CLOCK.search(x)
        and any(
            v == place and re.search(r"\b" + re.escape(k) + r"\b", x, re.IGNORECASE)
            for k, v in places.items()
        )
    ]
    return choices[0] if len(choices) == 1 else ""


def retain_tag(fragment, pattern):
    known = re.findall(r"[A-Z0-9]+", pattern)
    if not known or not all(
        re.search(r"\b" + re.escape(t) + r"\b", fragment) for t in known
    ):
        return "?" * len(pattern)
    return pattern


def run(notes, base, windows, lab):
    verify(notes, lab, "seal.csv", STUDY)
    items, spec, roads, reports = inputs(notes, windows)
    parts = load(lab / "fragments.json")
    proposals = csv_rows(notes / "temporal-agreement/proposals.csv")
    joined = {}
    solo = {}
    records = []
    for i, r in enumerate(reports):
        fragments = parts[r["id"]]
        text = "".join(fragments)
        assert text == r["text"]
        row = decode(r | {"text": text}, proposals[i], spec["places"])
        if i not in items:
            assert row["origin"] != r["id"]
            continue
        x = items[i]
        assert x["id"] == row["origin"] and row["pattern"] == x["pattern"]
        piece = anchor(fragments, x["place"], spec["places"])
        tag = retain_tag(piece, x["pattern"])
        if piece:
            solo[i] = x | {"pattern": mask(tag, piece)}
        joined[i] = x | {"pattern": mask(x["pattern"], text)}
        records.append(
            {
                "report": r["id"],
                "parts": len(fragments),
                "clock": int(bool(piece)),
                "known": int(bool(x["pattern"].strip("?"))),
                "visible": int(bool(tag.strip("?"))),
            }
        )
    assert len(joined) == 18 and sum(len(r["text"]) + 16 for r in reports) <= LIMIT
    bad = conflicts(joined, roads, base, lab)
    last = max(
        [x[-1] for x in spec["anchors"]] + [x["received"] for x in joined.values()]
    )
    expected = {
        (r["stage"], r["report"]): r
        for r in csv_rows(windows / "stress.csv")
        if r["kind"] == "original" and r["policy"] == "visibility"
    }
    rels = {
        (r["stage"], r["a"], r["b"]): r["answer"]
        for r in csv_rows(windows / "revision-pairs.csv")
        if r["policy"] == "visibility"
    }
    results = []
    comparisons = []
    retained = {
        i: solo.get(i, x | {"pattern": "?" * len(x["pattern"])})
        for i, x in joined.items()
    }
    precise = {i: joined[i] for i in solo}
    for name, data in (
        ("fragment", solo),
        ("linked", joined),
        ("retain", retained),
        ("precise", precise),
    ):
        cached = {}
        for stage in ("arrival", "final"):
            clocks = {}
            for i, r in joined.items():
                cut = r["received"] if stage == "arrival" else last
                if cut not in cached:
                    cached[cut] = summarize(
                        domains(data, spec["anchors"], roads, cut), bad, 0
                    )
                _, count, sets, _ = cached[cut]
                options = sets.get(i, [])
                ids = {v for v, _, _ in options}
                times = {t for _, t, _ in options}
                clocks[i] = (min(times), max(times)) if times else None
                value = consensus(ids)
                if name == "linked":
                    previous = expected[stage, r["id"]]
                    assert (
                        previous["pick"] == value and int(previous["worlds"]) == count
                    )
                results.append(
                    {
                        "policy": name,
                        "stage": stage,
                        "report": r["id"],
                        "pick": value,
                        "choices": len(ids),
                        "visible": int(i in data),
                        "worlds": count,
                    }
                )
            for i, j in combinations(joined, 2):
                a, b = joined[i]["id"], joined[j]["id"]
                value = str(order(clocks[i], clocks[j]))
                if name == "linked":
                    assert value == rels[stage, a, b]
                comparisons.append(
                    {"policy": name, "stage": stage, "a": a, "b": b, "answer": value}
                )
    save(lab / "fragments.csv", records)
    save(
        lab / "vehicles.csv",
        [r for r in results if r["policy"] in ("fragment", "linked")],
    )
    save(
        lab / "clock-vehicles.csv",
        [r for r in results if r["policy"] in ("retain", "precise")],
    )
    save(
        lab / "comparisons.csv",
        [r for r in comparisons if r["policy"] in ("fragment", "linked")],
    )
    save(
        lab / "clock-comparisons.csv",
        [r for r in comparisons if r["policy"] in ("retain", "precise")],
    )


def score(notes, lab):
    verify(notes, lab, "report-seal.csv", STUDY)
    key = {
        r["id"]: r
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    out = []
    verify(notes, lab, "clock-seal.csv", STUDY)
    for p in ("fragment", "linked", "retain", "precise"):
        prefix = "clock-" if p in ("retain", "precise") else ""
        for stage in ("arrival", "final"):
            tally = Counter()
            for r in csv_rows(lab / (prefix + "vehicles.csv")):
                if (p, stage) != (r["policy"], r["stage"]):
                    continue
                status = (
                    "unknown"
                    if r["visible"] == "0"
                    else "conflict"
                    if r["choices"] == "0"
                    else "ambiguous"
                    if r["pick"] == "U"
                    else "right"
                    if r["pick"] == key[r["report"]]["entity"]
                    else "wrong"
                )
                tally[status] += 1
            assert sum(tally.values()) == 18
            for r in csv_rows(lab / (prefix + "comparisons.csv")):
                if (p, stage) != (r["policy"], r["stage"]):
                    continue
                truth = str(
                    compare(key[r["a"]]["truth_minute"], key[r["b"]]["truth_minute"])
                )
                tally[
                    "open"
                    if r["answer"] == "U"
                    else "correct_order"
                    if r["answer"] == truth
                    else "wrong_order"
                ] += 1
            assert sum(tally.values()) == 171
            out.append(
                dict(
                    policy=p,
                    stage=stage,
                    **{
                        k: tally[k]
                        for k in (
                            "right",
                            "wrong",
                            "ambiguous",
                            "conflict",
                            "unknown",
                            "correct_order",
                            "wrong_order",
                            "open",
                        )
                    },
                )
            )
    save(lab / "reports.csv", out)


if __name__ == "__main__":
    from measure import sha

    if sys.argv[1] == "run":
        run(*map(Path, sys.argv[2:]))
        lab = Path(sys.argv[-1])
        save(
            lab / "clock-seal.csv",
            [
                {"file": f, "sha256": sha(lab / f)}
                for f in ("clock-vehicles.csv", "clock-comparisons.csv")
            ],
        )
        save(
            lab / "report-seal.csv",
            [
                {"file": f, "sha256": sha(lab / f)}
                for f in ("fragments.csv", "vehicles.csv", "comparisons.csv")
            ],
        )
    else:
        score(*map(Path, sys.argv[2:]))
