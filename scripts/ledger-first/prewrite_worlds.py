"""Find observationally indistinguishable alternatives in the fictional case."""

import sys
from collections import defaultdict
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs, worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from prewrite import STUDY
from reader import digest, load
from role_match_score import report_scores


def reserve(lex, flags):
    extra = sorted(k for k in flags if flags[k] == "1" and k not in lex)
    return (lex[:2] + extra + lex[2:])[:3]


def alternatives(paths, i):
    rest = defaultdict(dict)
    for w in paths:
        key = tuple(sorted((j, tuple(x)) for j, x in w.items() if j != i))
        v, t, _ = w[i]
        rest[key].setdefault(v, t)
    for other, values in rest.items():
        if len(values) > 1:
            a, b = sorted(values)[:2]
            return digest(other), a, values[a], b, values[b]
    return None


def run(notes, base, windows, out):
    lab = out / "extra"
    verify(notes, out / "police", "seal.csv", STUDY + "/police")
    assert sha(out / "police/links.csv") == sha(notes / STUDY / "police/links.csv")
    items, spec, roads, texts = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, base, lab)
    views = load(out / "police/relations.json")
    proposals = {
        name: [f"r{x[0]:02}" for x in xs]
        for name, arm, _, xs in load(out / "police/options.json")
        if arm == "lex"
    }
    histories = {}
    cases = []
    rows = []
    for r in csv_rows(out / "police/links.csv"):
        k = r["stage"] + "-" + r["report"]
        i = next(j for j, x in items.items() if x["id"] == r["report"])
        cut = int(r["cut"])
        if cut not in histories:
            pool = domains(items, spec["anchors"], roads, cut)
            histories[cut] = list(worlds(pool, bad, 0))
        paths = histories[cut]
        assert paths
        flags = views[k]["visible"]
        opt = reserve(proposals[k], flags)
        allowed = [x for x in opt if flags[x] == "1"]
        assert len(opt) == len(set(opt)) <= 3 and bool(allowed) == (
            "1" in flags.values()
        )
        possible = sorted({v[i][0] for v in paths})
        assert (len(possible) > 1) == (r["vehicle"] == "U")
        pair = alternatives(paths, i)
        cases.append(
            {
                "name": k,
                "cut": cut,
                "worlds": len(paths),
                "vehicles": len(possible),
                "isolated_change": int(bool(pair)),
                **dict(
                    zip(
                        ("other_digest", "left", "left_time", "right", "right_time"),
                        pair or [""] * 5,
                        strict=True,
                    )
                ),
            }
        )
        rows.append(
            {
                **{
                    x: r[x]
                    for x in (
                        "stage",
                        "report",
                        "cut",
                        "available",
                        "history",
                        "vehicle",
                    )
                },
                "reserved": next(iter(opt), ""),
                "reserved_safe": next(iter(allowed), ""),
            }
        )
    save(lab / "cases.csv", cases)
    save(lab / "links.csv", rows)
    report_scores(notes, lab, "links.csv", ("reserved",))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
