"""Exploratory controls. Preserve the original sealed predictions."""

import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from itertools import combinations, product
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from elapsed import elapsed_clock
from identity_slots_dates import verify
from measure import save, sha
from operation_router import difference, route, spread
from operation_router_pack import NAME, restore
from reader import load
from recursive_reports import READERS
from span_read import bag
from specialist_extract import fictional

SIZES = (288, 384)


def typed(text):
    value = difference(text)
    q = text.casefold()
    if not value or re.search(
        r"\b(?:or|might|possibly|maybe|per|not|instead|about|around)\b|/", q
    ):
        return None
    a, b, unit = value
    match = re.search(r"how many (?:more |fewer )?([a-z]+)", q)
    if match:
        if unit != match[1].removesuffix("s"):
            return None
    elif re.search(r"how much (?:longer|shorter)", q):
        if unit not in ("minute", "hour", "day", "week"):
            return None
    elif "percentage points" in q:
        if unit != "%":
            return None
        unit = "percentage point"
    else:
        return None
    return abs(a - b), unit


def order(a, b):
    if not a or not b:
        return "U"
    if a[1] < b[0]:
        return -1
    if b[1] < a[0]:
        return 1
    return 0 if a[0] == a[1] == b[0] == b[1] else "U"


def uncertainty(notes, prior, lab):
    reports, spec = fictional(notes / "temporal-agreement")
    anchor = datetime.fromisoformat(spec["reference"])
    origin = anchor.hour * 60 + anchor.minute
    known = {
        (x["report"], x["cut"]): x
        for x in csv_rows(lab / "police.csv")
        if x["mode"] == "m720"
    }
    rows = []
    inputs = []
    checks = []
    for cut, epsilon in product(("arrival", "final"), (0, 1, 2, 5)):
        times = {}
        for r in reports:
            item = known[r["id"], cut]
            bounds = None
            if item["minute"] != "U":
                t = int(item["minute"])
                bounds = t, t
            elif item["reason"] == "qualified":
                text, count = re.subn(
                    r"\b(?:around|approximately|about)\s+(?=\d{1,2}:\d\d\b)",
                    "",
                    r["text"],
                    flags=re.IGNORECASE,
                )
                receipt = int(r["received"])
                why, options = elapsed_clock(text, origin, receipt, 720)
                if count == 1 and why == "selected" and len(options) == 1:
                    t = receipt - options[0]
                    bounds = max(receipt - 719, t - epsilon), min(receipt, t + epsilon)
            times[r["id"]] = bounds
        for a, b in combinations(times, 2):
            left, right = times[a], times[b]
            value = order(left, right)
            rows.append(
                {"a": a, "b": b, "cut": cut, "epsilon": epsilon, "answer": value}
            )
            if left and right:
                u, v = left
                x, y = right
                inputs.append({"uid": len(rows), "u": u, "v": v, "x": x, "y": y})
                checks.append([u, v, x, y, 2 if value == "U" else value])
    with DB(prior / "probe", lab / "interval.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS z
        CREATE (:ClockRange {lo:z.u,hi:z.v})-[:COMPARE {uid:z.uid}]->(:ClockRange {lo:z.x,hi:z.y})""",
            inputs,
        )
        actual = db.run("""MATCH (a:ClockRange)-[r:COMPARE]->(b:ClockRange)
        RETURN r.uid,CASE WHEN a.hi<b.lo THEN -1 WHEN b.hi<a.lo THEN 1
        WHEN a.lo=a.hi AND b.lo=b.hi AND a.lo=b.lo THEN 0 ELSE 2 END""")
        assert sorted(actual) == [
            [x["uid"], y[-1]] for x, y in zip(inputs, checks, strict=True)
        ]
        for uid, result in actual:
            rows[uid - 1]["answer"] = result if result != 2 else "U"
    save(lab / "intervals.csv", rows)
    (lab / "bounds.json").write_text(json.dumps(checks))
    print(len(checks), "clock intervals checked", flush=True)


def more(s, notes, prior, lab):
    verify(notes, lab, "seal.csv", NAME)
    uncertainty(notes, prior, lab)
    results = []
    units = []
    folder = lab / "extra"
    folder.mkdir(exist_ok=True)
    saved = []
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
        words = {k: {w for x in xs for w in bag(x[2])} for k, xs in bank.items()}
        freq = Counter(w for ws in words.values() for w in ws)
        pools = load(prior / "pool" / file)
        questions = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        selected = {}
        for i, (row, group) in enumerate(zip(questions, pools, strict=True), 1):
            q = row["question"]
            op = route(q)
            n = f"{scope}-{i}"
            if op == "difference":
                raw = difference(q)
                proposed = typed(q)
                units.append(
                    {
                        "name": n,
                        "unit": raw[2] if raw else "U",
                        "raw": abs(raw[0] - raw[1]) if raw else "U",
                        "answer": proposed[0] if proposed else "U",
                    }
                )
            if op != "sequence":
                continue
            query = bag(q)
            scores = {
                k: sum(
                    math.log((len(bank) + 1) / (freq[w] + 0.5))
                    for w in sorted(query & ws)
                )
                for k, ws in words.items()
            }
            ranked = sorted(bank, key=lambda k: -scores[k])
            for arm, alt in zip(READERS, reversed(READERS), strict=True):
                order = list(dict.fromkeys(group[arm] + group[alt] + ranked))
                for limit in SIZES:
                    cost, parts = spread(bank, order[:limit], q)
                    assert restore(bank, parts)[0] == cost
                    selected[f"{n}_{arm}_{limit}"] = parts
                    results.append(
                        {
                            "name": n,
                            "arm": arm,
                            "limit": limit,
                            "turns": len(parts),
                            "size": cost,
                        }
                    )
        path = folder / file
        path.write_text(json.dumps(selected, separators=(",", ":")))
        saved.append({"file": "extra/" + file, "sha256": sha(path)})
    save(lab / "units.csv", units)
    save(lab / "sizes.csv", results)
    save(
        lab / "extra-seal.csv",
        saved
        + [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("units.csv", "sizes.csv", "intervals.csv", "bounds.json")
        ],
    )


if __name__ == "__main__":
    more(*map(Path, sys.argv[1:]))
