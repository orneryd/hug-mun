"""Preserve rival source assertions before choosing one per proposed event."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, consensus, domains, inputs, worlds
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from joint_assignment import certificate, greedy, solve
from measure import save, sha
from reader import digest, load
from timeline_axes import STUDY as AXES
from timeline_axes import SYSTEM
from timeline_axes_graph import select

METHODS = (
    "independent",
    "qwen",
    "first_span",
    "joint_span",
    "first_turn",
    "joint_turn",
)


def choices(opts, model, checks):
    result = {"independent": [o[0] if o else None for o in opts], "qwen": model}
    for kind, width in (("span", 2), ("turn", 1)):
        keys = sorted({tuple(x[:width]) for row in opts for x in row})
        idx = {k: i for i, k in enumerate(keys)}
        menu = [{idx[tuple(x[:width])]: x for x in row} for row in opts]
        assert list(map(len, menu)) == list(map(len, opts))
        weights = {
            (i, k): x[2] / opts[i][0][2] if opts[i][0][2] else 0
            for i, group in enumerate(menu)
            for k, x in group.items()
        }
        joint = solve(weights, range(len(opts)), range(len(keys)))
        checks.append(certificate(weights, joint))
        for method, proposal in (("first", greedy(menu)), ("joint", joint)):
            result[method + "_" + kind] = [
                group.get(proposal.get(i)) for i, group in enumerate(menu)
            ]
    return result


def graph(db, bank, cases, scope):
    db.run("CREATE CONSTRAINT assertion FOR (s:Assertion) REQUIRE s.key IS NODE KEY")
    db.run(
        "CREATE CONSTRAINT visibility FOR (s:Assertion) REQUIRE temporal.epoch(s.since,s.until) GROUP BY s.key"
    )
    db.run("CREATE CONSTRAINT line FOR (d:Proposal) REQUIRE d.key IS NODE KEY")
    lines = []
    records = {}
    links = []
    for name, c in cases.items():
        for i, opts in enumerate(c["options"]):
            key = f"{name}/{i}"
            lines.append({"key": key, "caseId": name, "slot": i})
            for rank, (t, j, score) in enumerate(opts):
                source = f"{scope}/{t}/{j}"
                lo, hi, text, *_ = bank[str(t)][j]
                records[source] = {
                    "key": source,
                    "t": t,
                    "j": j,
                    "lo": lo,
                    "hi": hi,
                    "text": text,
                }
                links.append({"line": key, "src": source, "rank": rank, "score": score})
    write_batches(
        db,
        "UNWIND $batch AS x CREATE (:Proposal {key:x.key,caseId:x.caseId,slot:x.slot})",
        lines,
    )
    write_batches(
        db,
        """UNWIND $batch AS x CREATE (:Assertion {key:x.key,since:x.t,idx:x.j,lo:x.lo,hi:x.hi,body:x.text})""",
        list(records.values()),
    )
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (d:Proposal {key:x.line}),(s:Assertion {key:x.src})
        CREATE (d)-[:POSSIBLE {rank:x.rank,quality:x.score}]->(s)""",
        links,
    )
    stop = max(map(int, bank))
    opts = {k: [[] for _ in v["options"]] for k, v in cases.items()}
    for tick in (stop // 2, stop):
        got = db.run(
            """MATCH (d:Proposal)-[r:POSSIBLE]->(s:Assertion)
            WHERE s.since <= $tick AND (s.until IS NULL OR $tick < s.until)
            RETURN d.caseId,d.slot,r.rank,s.since,s.idx,r.quality,s.lo,s.hi,s.body""",
            {"tick": tick},
        )
        assert len(got) == sum(
            x[0] <= tick for c in cases.values() for row in c["options"] for x in row
        )
        for name, i, rank, t, j, score, lo, hi, text in sorted(got):
            assert [t, j, score] == cases[name]["options"][i][rank] and t <= tick
            assert [lo, hi, text] == bank[str(t)][j][:3]
            if tick == stop:
                opts[name][i].append([t, j, score])
    assert opts == {name: c["options"] for name, c in cases.items()}
    return opts


def clip(case, bank, expected):
    for limit in (200, 120, 80, 48):
        blocks = [case["q"]]
        for i in case["order"]:
            rows = ["Proposal " + case["lines"][i]]
            rows.extend(
                c + " " + bank[str(t)][j][2][:limit]
                for c, (t, j, _) in zip("ABC", sorted(case["options"][i]))
            )
            blocks.append("\n".join(rows))
        chars = len(SYSTEM) + len("\n\n".join(blocks))
        if chars <= 16000:
            assert chars == expected or expected == 0 and len(case["lines"]) == 1
            return limit, chars
    raise AssertionError("no bounded input")


def project(notes, base, axes, out):
    for r in csv_rows(notes / AXES / "seal.csv"):
        if r["file"] in ("cases.json", "inputs.csv", "reader.csv"):
            assert sha(axes / r["file"]) == r["sha256"]
    groups = defaultdict(dict)
    for name, c in load(axes / "cases.json").items():
        groups[name.rsplit("-", 1)[0]][name] = c
    assert len(groups) == 100 and sum(map(len, groups.values())) == 234
    answers = {r["name"]: r["letters"] for r in csv_rows(axes / "reader.csv")}
    costs = {r["name"]: int(r["chars"]) for r in csv_rows(axes / "inputs.csv")}
    assert max(costs.values()) <= 16000
    checks = []
    result = {}
    summary = []
    for scope, cases in groups.items():
        bank = load(base / "graph" / (scope + ".json"))[1]
        with DB(base / "probe", out / "options.log") as db:
            candidates = graph(db, bank, cases, scope)
        for name, c in cases.items():
            model, _ = select(c, answers.pop(name, ""))
            options = candidates[name]
            choices_by_method = choices(options, model, checks)
            cap, chars = clip(c, bank, costs.get(name, 0))
            saved = {"cap": cap}
            for method, selected in choices_by_method.items():
                assert len(selected) == len(options)
                entries = [
                    None if item is None else options[i].index(item)
                    for i, item in enumerate(selected)
                ]
                saved[method] = entries
                hits = [x for x in selected if x is not None]
                summary.append(
                    {
                        "name": name,
                        "method": method,
                        "lines": len(options),
                        "available": sum(map(len, options)),
                        "picked": len(hits),
                        "turns": len({x[0] for x in hits}),
                        "assertions": len({tuple(x[:2]) for x in hits}),
                        "chars": chars,
                        "digest": digest(entries),
                    }
                )
            result[name] = saved
    assert not answers and len(checks) == 468
    save(out / "proposals.csv", summary)
    (out / "choices.json").write_text(json.dumps(result))
    (out / "evidence.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))


def unique_minute(w):
    return len({(v, t) for v, t, _ in w.values()}) == len(w)


def police(notes, base, windows, out):
    items, spec, roads, reports = inputs(notes, windows)
    for i, x in items.items():
        x["pattern"] = mask(x["pattern"], reports[i]["text"])
    bad = conflicts(items, roads, base, out)
    last = max(
        [a[-1] for a in spec["anchors"]] + [r["received"] for r in items.values()]
    )
    table = []
    for stage in ("arrival", "final"):
        for cut in (
            sorted({r["received"] for r in items.values()})
            if stage == "arrival"
            else [last]
        ):
            pool = domains(items, spec["anchors"], roads, cut)
            paths = list(worlds(pool, bad, 0))
            assert paths
            for method, keep in (
                ("shared", paths),
                ("exclusive", [w for w in paths if unique_minute(w)]),
            ):
                for i in pool:
                    if stage == "arrival" and items[i]["received"] != cut:
                        continue
                    ids = {w[i][0] for w in keep}
                    table.append(
                        {
                            "stage": stage,
                            "method": method,
                            "report": items[i]["id"],
                            "cut": cut,
                            "worlds": len(keep),
                            "choices": len(ids),
                            "pick": consensus(ids) if ids else "X",
                        }
                    )
    assert len(table) == 72
    save(out / "vehicles.csv", table)


if __name__ == "__main__":
    notes, base, windows, axes, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    project(notes, base, axes, out)
    police(notes, base, windows, out)
    save(
        out / "seal.csv",
        [
            {"file": f, "sha256": sha(out / f)}
            for f in ("proposals.csv", "choices.json", "evidence.jsonl", "vehicles.csv")
        ],
    )
