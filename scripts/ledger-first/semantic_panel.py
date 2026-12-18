"""Use unchanged split text unless an association can actually reach the reader."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from leads_luna import write
from measure import save, sha
from partial_panel import main
from premise_trial import packet, select
from reader import digest, load

ARMS = ["pool", "fields", "split", "unverified", "rule", "joint"]
DISPLAY = {"roles": "unverified", "one": "rule", "two": "joint"}


def links_for_scope(rows, links):
    related = defaultdict(list)
    for row in links:
        if row["vote"] == "S" or row["rule"] == "True":
            related[int(row["p"])].append(row)
    out = []
    for pid, xs in related.items():
        p = rows[pid]
        assert pid == p["id"] and p["kind"] == "premise"
        support = [x for x in xs if x["rule"] == "True"]
        assert len(support) <= 1 and all(
            x["rule"] == "True" for x in xs if x["joint"] == "True"
        )
        chosen = support or xs
        out.append(
            p
            | {
                "level": (2 if support[0]["joint"] == "True" else 1) if support else 0,
                "links": [int(x["r"]) for x in chosen],
                "conflict": any(x["conflict"] == "True" for x in chosen),
            }
        )
    return out


def build(source, prev, lab):
    ctr = {a: load(prev / a / "packets.json") for a in ARMS[:3]}
    old = {(r["name"], r["arm"]): r for r in csv_rows(prev / "selection.csv")}
    groups = defaultdict(list)
    for row in csv_rows(lab / "links.csv"):
        if row["demo"] == "0":
            groups[row["scope"]].append(row)
    panels = {a: {} for a in ARMS}
    trace = []
    for inv in csv_rows(source / "guarded/inventory.csv"):
        scope = inv["scope"]
        a = source / "guarded/claims" / (scope + ".json")
        b = source / "inputs" / (scope + ".json")
        assert sha(a) == inv["claims_sha"] and sha(b) == inv["input_sha"]
        raw, rows = dict(load(b)), load(a)
        candidates = links_for_scope(rows, groups[scope])
        for j in (1, 2):
            name = f"{scope}-{j}"
            base = ctr["split"][name]
            pairs = old[name, "fields"]["pairs"]
            matches = select(base, candidates, raw)
            chosen = matches[:2]
            while (result := packet(base, chosen, rows, raw, pairs)) is None:
                chosen.pop()
            texts, external = result
            for arm in ARMS[:3]:
                panels[arm][name] = ctr[arm][name]
            for key, arm in DISPLAY.items():
                panels[arm][name] = base | {"evidence": texts[key]}
            for arm in ARMS:
                item = panels[arm][name]
                text = item["evidence"]
                assert item["ids"] == base["ids"] and len(text) <= 16000
                if arm in ctr:
                    assert digest(text) == old[name, arm]["packet"]
                shown = chosen if arm not in ctr else []
                trace.append(
                    {
                        "name": name,
                        "arm": arm,
                        "packet": digest(text),
                        "chars": len(text),
                        "pairs": old[name, arm]["pairs"] if arm in ctr else pairs,
                        "visible": len(matches) if arm not in ctr else 0,
                        "premises": " ".join(str(x["id"]) for x in shown),
                        "external": external if shown else 0,
                        "marked": sum(
                            x["level"] >= (1 if arm == "rule" else 2) for x in shown
                        )
                        if arm in ("rule", "joint")
                        else 0,
                    }
                )
    for arm, panel in panels.items():
        assert len(panel) == 200
        (lab / arm).mkdir(exist_ok=True)
        # Keep baseline order for the existing reader.
        write(lab / arm / "packets.json", {k: panel[k] for k in ctr["pool"]})
        print(
            arm,
            sum(panel[k] != ctr["split"][k] for k in panel),
            "changed vs split",
            sum(x["marked"] for x in trace if x["arm"] == arm),
            "marked",
        )
    save(lab / "selection.csv", trace)


def reuse(lab, prev):
    """Only allow a cache-only grade copy for byte-identical packets."""
    for a in ARMS:
        old = a if a in ARMS[:3] else "split"
        assert load(lab / a / "packets.json") == load(prev / old / "packets.json")
    for f in ("temporal.csv", "grades.csv"):
        rows = list(csv_rows(prev / f))
        save(
            lab / f,
            [
                r | {"arm": a}
                for a in ARMS
                for r in rows
                if r["arm"] == (a if a in ARMS[:3] else "split")
            ],
        )


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(*map(Path, sys.argv[2:]))
    elif sys.argv[1] == "reuse":
        reuse(*map(Path, sys.argv[2:]))
    else:
        main(ARMS)
