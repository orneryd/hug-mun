"""Source labels and cached credits are only opened after the blind run."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from assertion_trial import MODES, read_index
from clauses import csv_rows
from measure import save, sha
from observation_audit import verify_scores
from reader import digest, load
from request_audit import compare
from resolve_audit import labels

ARMS = ["split", "qualified_chain", *MODES]


def audit(lab, prev, base, overlay, notes):
    hashes = {
        x["path"]: x["sha256"]
        for x in csv_rows(notes.parent / "temporal-independent/hashes.csv")
    }
    assert sha(prev / "temporal.csv") == hashes["temporal.csv"]
    scores = {(x["name"], x["arm"]): x for x in csv_rows(prev / "temporal.csv")}
    decisions = {(r["name"], r["arm"]): r for r in csv_rows(lab / "decisions.csv")}
    assert len(decisions) == 600
    gold = {n: g for n, _, _, g in labels(base)}
    assert len(gold) == 200 and sum(bool(g) for g in gold.values()) == 195
    observed = []
    packets = load(prev / "split/packets.json")
    results = []
    for name, g in gold.items():
        for arm in ARMS[:2]:
            results.append(scores[name, arm])
    for arm in MODES:
        candidate = load(lab / arm / "packets.json")
        # This run had zero exposure. Never reuse an answer following an input change.
        assert candidate == packets
        for name, g in gold.items():
            r = decisions[name, arm]
            assert (
                r["packet"] == digest(candidate[name]["evidence"])
                and r["changed"] == "0"
            )
            for j, side in enumerate("ab"):
                t = r["turn_" + side]
                r["cited_" + side] = int(int(t) in g[j]) if g and t else ""
            results.append(scores[name, "split"] | {"arm": arm})
    for inv in csv_rows(lab / "inventory.csv"):
        scope = inv["scope"]
        index = read_index(lab, inv)
        for j in (1, 2):
            name = f"{scope}-{j}"
            g = gold[name]
            if not g:
                continue
            for mode in MODES:
                a, b = [
                    [
                        x
                        for turn in side
                        for x in index.get(turn, [])
                        if mode == "linked" or x["method"] == "direct"
                    ]
                    for side in g
                ]
                ordered = any(
                    0 < x["ordinal"] < y["ordinal"]
                    and (mode != "turns" or x["turn"] != y["turn"])
                    for x in a
                    for y in b
                )
                observed.append(
                    {
                        "name": name,
                        "arm": mode,
                        "a": int(bool(a)),
                        "b": int(bool(b)),
                        "both": int(bool(a and b)),
                        "full": int(
                            all(any(x["ordinal"] for x in side) for side in (a, b))
                        ),
                        "ordered": int(ordered),
                    }
                )
    save(notes / "cited.csv", observed)
    save(notes / "decisions.csv", list(decisions.values()))
    save(notes / "temporal.csv", results)
    with TemporaryDirectory(dir=lab) as temp:
        folder = Path(temp)
        for key in [*ARMS[:2], "grades", "answers"]:
            (folder / key).symlink_to(prev / key)
        for mode in MODES:
            (folder / mode).symlink_to(lab / mode)
        (folder / "temporal.csv").symlink_to(notes / "temporal.csv")
        verify_scores(folder, prev, base, overlay, "temporal.csv", list(packets), ARMS)
    compare(
        results,
        ["original", "corrected"],
        notes,
        "reader.csv",
        ARMS,
        [("split", m) for m in MODES] + [("qualified_chain", "linked")],
    )
    for src in ["inventory.csv", "build/assertion-walk.txt"]:
        (notes / Path(src).name).write_bytes((lab / src).read_bytes())
    save(
        notes / "hashes.csv",
        [
            {"path": k, "sha256": sha(lab / k)}
            for k in [
                "cases.json",
                "walks.json",
                "decisions.csv",
                "inventory.csv",
                *[m + "/packets.json" for m in MODES],
            ]
        ],
    )
    for mode in MODES:
        print(
            mode,
            {
                k: sum(x[k] for x in observed if x["arm"] == mode)
                for k in ("a", "b", "both", "full", "ordered")
            },
        )
        print(
            [
                sum(
                    r["cited_" + s] == 1 for r in decisions.values() if r["arm"] == mode
                )
                for s in "ab"
            ]
        )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
