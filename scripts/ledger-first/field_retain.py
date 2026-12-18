"""Post hoc retention diagnostic. No date-to-action links or status assumptions."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from fields_ingest import STAMP, calendar_fields
from frame_infer import sources
from measure import save, sha
from reader import load


def mentions(text):
    for m in STAMP.finditer(text):
        value = calendar_fields(m[0])
        if value["day"]:
            yield (m.start(), m.end(), value["month"], value["day"], value["year"])


def freeze(f, prior, ref, lab):
    list(sources(prior, ref))
    inventory = []
    for row in csv_rows(prior / "inventory.csv"):
        scope = row["scope"]
        path = f / "inputs" / (scope + ".json")
        assert sha(path) == row["input"]
        for turn, text in load(path):
            for start, end, month, day, year in mentions(text):
                inventory.append(
                    {
                        "scope": scope,
                        "turn": turn,
                        "start": start,
                        "end": end,
                        "month": month,
                        "day": day,
                        "year": year,
                    }
                )
    save(lab / "unassigned.csv", inventory)


def evaluate(prior, ref, prev, lab, b, n):
    from frame_score import interval
    from resolve_audit import labels

    pools = defaultdict(lambda: defaultdict(list))
    for scope, _, text, x in sources(prior, ref):
        pools["old"][scope, x["turn"]].append(text)
    rows = csv_rows(lab / "unassigned.csv")
    for r in rows:
        pools["dates"][r["scope"], int(r["turn"])].append(r)
    packets = load(prev / "split/packets.json")
    panels = load(lab / "predictions.json")
    gold = {name: g for name, _, _, g in labels(b)}
    counts = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for p in panels:
        name = p["name"]
        if not gold[name]:
            continue
        scope = name.rsplit("-", 1)[0]
        evidence = packets[name]["evidence"]
        assert len(evidence) <= 16000
        for i, s in enumerate(p["sides"]):
            ranks = s["views"]["hybrid"]
            target = gold[name][i]
            options = {
                k: {t for t in ranks if (scope, t) in pool} for k, pool in pools.items()
            }
            options["union"] = options["dates"] | options["old"]
            for arm, turns in options.items():
                c = counts[arm]
                c["mapped"] += 1
                c["turns"] += len(turns)
                c["top24_total"] += len(ranks)
                c["multiple_turns"] += int(len(turns) > 1)
                hit = int(bool(turns & target))
                c["covered"] += hit
                paired[arm][scope][0] += hit - int(bool(options["old"] & target))
                paired[arm][scope][1] += 1
                if arm == "dates":
                    c["mentions"] += sum(len(pools[arm][scope, t]) for t in turns)
                    c["multi_date_turns"] += sum(
                        len(pools[arm][scope, t]) > 1 for t in turns
                    )
                    c["target_with_visible_day"] += int(
                        any(
                            list(mentions(excerpt(evidence, t))) for t in turns & target
                        )
                    )
    out = []
    for arm, c in counts.items():
        lo, hi = interval(paired[arm])
        out.append(
            dict(arm=arm, **c, low_pp=lo, high_pp=hi)
            | {
                k: c.get(k, "")
                for k in ("mentions", "multi_date_turns", "target_with_visible_day")
            }
        )
    save(n / "retention.csv", out)
    save(
        n / "offsets.csv",
        [
            {
                "sha256": sha(lab / "unassigned.csv"),
                "mentions": len(rows),
                "turns": len(pools["dates"]),
                "unknown_year": sum(r["year"] == "0" for r in rows),
            }
        ],
    )


if __name__ == "__main__":
    f, prior, ref, prev, lab, b, n = map(Path, sys.argv[1:])
    freeze(f, prior, ref, lab)
    evaluate(prior, ref, prev, lab, b, n)
