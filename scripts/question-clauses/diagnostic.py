"""Provenance and action comparison on scored hits. No changes to ranking."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path


def compare(base, out):
    verbs = json.loads((out / "request-verbs.json").read_text())
    plans = json.loads((out / "plans.json").read_text())
    rows = {
        g["scope"]: g["answers"]
        for g in map(json.loads, (out / "reads.jsonl").read_text().splitlines())
    }
    with (out / "aligned.csv").open() as f:
        hits = list(csv.DictReader(f))
    pairs = Counter((h["scope"], h["position"]) for h in hits)
    checks = []
    for h in hits:
        k = h["scope"]
        i = int(h["position"]) - 1
        j = int(h["side"]) - 1
        req = plans[k][i]["requests"][j]
        wanted = verbs[req["text"]]
        fields = json.loads((base / "frames" / (k + ".json")).read_text())
        ids = rows[k][i]["groups"][j]["keep"]
        frames = [fields[str(ids[int(n) - 1])] for n in h["ranks"].split("|")]
        evidence = {r["predicate"][2].lower() for r in frames if r["predicate"]}
        result = (
            "unknown"
            if not evidence or not wanted
            else "same"
            if wanted in evidence
            else "different"
        )
        checks.append(
            {
                "scope": k,
                "position": i + 1,
                "side": j + 1,
                "both": int(pairs[k, h["position"]] == 2),
                "verb": result,
                "initial": frames[0]["mode"],
                "local": h["modes"].split("|")[0],
            }
        )
    with (out / "actions.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(checks[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(checks)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
