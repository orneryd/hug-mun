"""Prepare a complete ordering for each reader. The page size is a display choice."""

import json
import sys
from collections import Counter
from pathlib import Path

from field_view import FieldReader
from measure import save
from retrieve import bindings

from relation import bind, features, plan, scores

ARMS = ("order", "words", "type", "both", "bound")


def rank(request, page, values, frames):
    candidates = []
    disputes = {}
    for pos, row in enumerate(page["rows"]):
        if row["challenges"]:
            disputes[row["user"]] = row["challenges"]
        for obs in row["observations"]:
            j = obs["observation"]
            x = values[j]
            f = features(request, x, frames[j])
            candidates.append((j, scores(pos, f), f))
    ranked = {}
    for n, name in enumerate(ARMS):
        ranked[name] = [r[0] for r in sorted(candidates, key=lambda r: -r[1][n])]
    assert len(set(ranked["order"])) == len(candidates)
    return {
        "request": request,
        "ranking": ranked,
        "disputes": disputes,
        "eligible": len(page["rows"]),
        "signals": {str(r[0]): r[2] for r in candidates},
    }


def display(result, values, frames, texts, offset=0, limit=12):
    order = result["ranking"]["bound"]
    if limit <= 0 or not 0 <= offset <= len(order):
        raise ValueError("invalid field cursor")
    rows = []
    for j in order[offset : offset + limit]:
        src, lo, hi, unit, value, *_ = values[j]
        item = frames[j]
        a, b = item["clause"]
        assert src == item["source"] and item["span"] == [lo, hi]
        rows.append(
            dict(
                **item,
                unit=unit,
                value=value,
                quote=texts[src][a:b],
                signals=result["signals"][str(j)],
                status="unverified",
            )
        )
    end = offset + len(rows)
    return {
        "rows": rows,
        "next_offset": end if end < len(order) else None,
        "decision": None,
        "report_challenges": result["disputes"],
    }


def run(s, parsed, out):
    queries = {
        (k, j): ts for k, j, ts in json.loads((parsed / "requests.json").read_text())
    }
    assert len(queries) == 2000
    stats = Counter()
    root = out / "bound"
    root.mkdir()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            reader = FieldReader(s / "chain-reader-v1/final/chains", graph)
            k = reader.scope
            raw = json.loads((out / "input" / (k + ".json")).read_text())
            reports = {r["id"]: r for r in raw["reports"]}
            texts = {src: r["text"] for src, r in reports.items()}
            syntax = {
                (src, a, b): ts
                for src, a, b, ts in json.loads((parsed / (k + ".json")).read_text())
            }
            _, slots = bindings(reports, graph["disputes"])
            frames = []
            values = graph["values"]
            for x in values:
                src, lo, hi = x[:3]
                item = bind(x, syntax[src, x[8], x[9]], texts[src])
                item["exact_challenges"] = [
                    graph["disputes"][i] for a, b, i in slots[src] if (lo, hi) == (a, b)
                ]
                frames.append(item)
                stats.update(
                    observations=1,
                    bound=int(bool(item["roles"])),
                    temporal=int(bool(item["temporal"])),
                )
            requests = []
            for i, q in enumerate(raw["questions"]):
                request = plan(q["text"], queries.pop((k, i)))
                page = reader.fetch(i, count=96)
                result = rank(request, page, values, frames)
                view = display(result, values, frames, texts)
                assert view["decision"] is None
                held = {
                    x["user"]: x["challenges"] for x in page["rows"] if x["challenges"]
                }
                assert view["report_challenges"] == held
                picked = set(result["ranking"]["bound"][:12])
                links = [
                    j
                    for j in result["ranking"]["order"]
                    if frames[j]["exact_challenges"]
                ]
                assert all(frames[j]["source"] in held for j in links)
                stats.update(
                    questions=1,
                    eligible_fields=len(result["signals"]),
                    reports=len(page["rows"]),
                    shown=len(view["rows"]),
                    empty=int(not view["rows"]),
                    report_challenges=len(held),
                    exact=len(links),
                    exact_shown=len(picked.intersection(links)),
                    request_actions=int(bool(request["actions"])),
                    request_time=int(bool(request["temporal"])),
                    match_action=sum(r["signals"][2] > 0 for r in view["rows"]),
                    match_argument=sum(r["signals"][2] > 1 for r in view["rows"]),
                    match_time=sum(r["signals"][3] for r in view["rows"]),
                )
                requests.append(result)
            (root / (k + ".json")).write_text(
                json.dumps(
                    {"frames": frames, "answers": requests}, separators=(",", ":")
                )
            )
            print(k, len(values), flush=True)
    assert not queries
    save(out / "flow.csv", [dict(sorted(stats.items()))])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
