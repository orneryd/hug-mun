"""Build two separate views. Receipt order is never a default event order."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from page import Reader


def report_view(src, text, unit, disputes):
    parts = unit["parts"]
    last = 0
    heads = {}
    passages = []
    for i, (a, b, anchors) in enumerate(parts):
        assert last == a and a < b <= len(text)
        for h in anchors:
            assert a <= h < b and h not in heads
            heads[h] = i
        passages.append({"span": [a, b], "actions": anchors, "ordinal": i})
        last = b
    assert last == len(text)
    relations = []
    for left, right, a, b, marker, blocks in unit["edges"]:
        assert text[a:b].lower() == marker
        relations.append(
            {
                "from_unit": heads[left],
                "to_unit": heads[right],
                "before": left,
                "after": right,
                "cue": [a, b],
                "review": blocks,
                "status": "review" if blocks or disputes else "reported",
            }
        )
    days = []
    for predicate, a, b, role, day, blocks in unit["dates"]:
        assert 0 <= a < b <= len(text)
        days.append(
            {
                "unit": heads[predicate],
                "predicate": predicate,
                "role": role,
                "day": day,
                "span": [a, b],
                "review": blocks,
                "status": "review" if blocks or disputes else "reported",
            }
        )
    return {
        "source": src,
        "mentions": passages,
        "relative": relations,
        "calendar": days,
        "disputes": disputes,
        "decision": None,
    }


def axis(rows):
    dates = defaultdict(list)
    rel = []
    for r in rows:
        for v in r["relative"]:
            rel.append([r["source"], v])
        for d in r["calendar"]:
            if d["status"] == "reported":
                dates[d["role"], d["day"]].append((r["source"], d["predicate"]))
    # A bucket is unordered. Competing date claims remain at their source.
    return {
        "by_day": [[role, day, dates[role, day]] for role, day in sorted(dates)],
        "links": rel,
        "decision": None,
    }


def read(reader, texts, units, qi, count=96):
    page = reader.fetch(qi, count=count)
    rows = []
    for pos in page["rows"]:
        src = pos["user"]
        r = report_view(src, texts[src], units[src], pos["challenges"])
        r.update(
            received=pos["reported_order"], reply=pos["reply"], episode=pos["episode"]
        )
        rows.append(r)
    return {
        "receipt": sorted(rows, key=lambda r: r["received"]),
        "event": axis(rows),
        "decision": None,
    }


def run(s, graph, out):
    prev = s / "clause-paths-v1"
    summary = Counter()
    per = {}
    dest = out / "pages"
    dest.mkdir()
    for path in sorted((graph / "projected").glob("*.json")):
        k = path.stem
        if k == "fiction":
            continue
        g = json.loads(path.read_text())
        units = g["rows"]
        assert units == json.loads((graph / "units" / path.name).read_text())
        frozen = json.loads((prev / "graph/spans" / path.name).read_text())
        assert g["answers"] == frozen["answers"]
        r = Reader(s / "chain-reader-v1/final/chains", k)
        texts = {
            x["id"]: x["text"]
            for x in json.loads((graph / "input" / path.name).read_text())["reports"]
        }
        assert list(texts) == r.keys and texts.keys() == units.keys()
        for src, text in texts.items():
            row = report_view(src, text, units[src], r.challenges[src])
            parts = row["mentions"]
            assert [h for part in parts for h in part["actions"]] == [
                x[2] for x in frozen["spans"][src]
            ]
            summary.update(
                reports=1,
                units=len(parts),
                multi=int(len(parts) > 1),
                act=sum(bool(p["actions"]) for p in parts),
                cues=len(row["relative"]),
                accepted=sum(x["status"] == "reported" for x in row["relative"]),
                opposite=sum(
                    x["before"] > x["after"] and x["status"] == "reported"
                    for x in row["relative"]
                ),
                dates=len(row["calendar"]),
                dated=sum(x["status"] == "reported" for x in row["calendar"]),
            )
        records = []
        for qi in range(20):
            view = read(r, texts, units, qi)
            addresses = [x["source"] for x in view["receipt"]]
            assert len(addresses) == len(set(addresses))
            links = view["event"]["links"]
            stated = [x for _, x in links if x["status"] == "reported"]
            days = view["event"]["by_day"]
            roles = Counter(role for role, day, values in days)
            stats = {
                "questions": 1,
                "reports": len(addresses),
                "multiple": sum(len(x["mentions"]) > 1 for x in view["receipt"]),
                "any_relative": int(bool(links)),
                "stated": int(bool(stated)),
                "reverse": int(any(x["before"] > x["after"] for x in stated)),
                "any_day": int(bool(days)),
                "distinct_days_same_role": int(any(n > 1 for n in roles.values())),
                "challenged": sum(bool(x["disputes"]) for x in view["receipt"]),
            }
            records.append(
                {"sources": addresses, "stats": stats, "event": view["event"]}
            )
        per[k] = records
        (dest / path.name).write_text(json.dumps(records, separators=(",", ":")))
    assert len(per) == 100 and summary["reports"] == 163559
    save(out / "inventory.csv", [dict(summary)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
