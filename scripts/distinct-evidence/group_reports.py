"""Compare grouping keys against authored origins without overwriting testimony."""

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save

REF = re.compile(r"\br\d+\b")


def groupkeys(record, pattern, visible):
    name = record["id"]
    parent = set(REF.findall(record["text"])) & (visible - {name})
    return {
        "wording": record["text"].strip().casefold(),
        "identifier": pattern if pattern.strip("?") else name,
        "cited": next(iter(parent)) if len(parent) == 1 else name,
    }


def run(dest, notes):
    with (notes / "reports.csv").open() as f:
        records = list(csv.DictReader(f))
    prior = {
        (x["id"], x["stage"]): x["pattern"]
        for x in json.loads((dest / "fragments.json").read_text())
    }
    out = []
    for stage, t in (("arrival", "receipt"), ("final", "final"), ("later31", "later")):
        for src in records:
            k = src["id"]
            cutoff = (
                int(src["received"])
                if stage == "arrival"
                else 31
                if stage == "later31"
                else max(int(x["received"]) for x in records)
            )
            visible = {r["id"] for r in records if int(r["received"]) <= cutoff}
            keys = groupkeys(src, prior[k, t], visible)
            links = {mode: [] for mode in keys}
            for other in records:
                j = other["id"]
                if j == k or j not in visible:
                    continue
                q = groupkeys(other, prior[j, t], visible)
                for mode, value in keys.items():
                    if value == q[mode]:
                        links[mode].append(j)
            out.append(
                {
                    "source": k,
                    "stage": stage,
                    "links": links,
                    "visible": sorted(visible - {k}),
                    "decision": None,
                }
            )
    (dest / "provenance.json").write_text(json.dumps(out, sort_keys=True))
    with (notes / "routes-key.csv").open() as f:
        key = {x["id"]: x for x in csv.DictReader(f)}
    stats = defaultdict(Counter)
    for row in json.loads((dest / "provenance.json").read_text()):
        a = key[row["source"]]
        need = {j for j in row["visible"] if key[j]["origin"] == a["origin"]}
        for mode, b in row["links"].items():
            extra = [key[j] for j in set(b) - need]
            stats[row["stage"], mode].update(
                queries=1,
                needed=len(need),
                recovered=len(need & set(b)),
                extra=len(extra),
                other_entity=sum(x["entity"] != a["entity"] for x in extra),
                different_minute=sum(
                    x["minute"] != a["minute"]
                    and min(int(x["minute"]), int(a["minute"])) >= 0
                    for x in extra
                ),
                different_color=sum(x["color"] != a["color"] for x in extra),
                exact=int(set(b) == need),
                empty=int(not b),
            )
    save(
        dest / "provenance.csv",
        [dict(stage=k, mode=m, **v) for (k, m), v in stats.items()],
    )


if __name__ == "__main__":
    run(
        Path(sys.argv[1]),
        Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement",
    )
