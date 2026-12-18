"""Replay report-time admission and verify the final NornicDB projection."""

import itertools
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dual_graph import gate
from measure import save, sha
from reader import digest, load


def req(item, history, d=0, k=0):
    return {"item": item, "history": history, "day": d, "known": k}


def project(rows, apply):
    tracks = defaultdict(list)
    claims = []
    for row in rows:
        track = tracks[row["topic"]]
        previous = [r for r in track if r["day"] == row["day"]]
        old = previous[-1]["id"] if row["correction"] and previous else ""
        r = dict(row, revises=old)
        if apply([req(r, track)])[0][0]:
            track.append(r)
            claims.append(r)
    return claims


def corpus(scope, claims):
    turns = defaultdict(list)
    changes = []
    for r in claims:
        assert r["scope"] == scope and r["id"] == f"e{r['turn']}.{r['start']}"
        turns[r["turn"]].append(
            {"offset": r["start"], "stop": r["stop"], "quote": r["text"]}
        )
        changes.append(
            {
                "id": r["id"],
                "source": r["id"],
                "subject": r["topic"],
                "field": r["field"],
                "value": r["id"],
                "revises": r["revises"],
                "since": r["day"],
                "recorded": r["turn"],
            }
        )
    return {
        "scope": scope,
        "reports": changes,
        "messages": [{"turn": t, "events": x} for t, x in turns.items()],
    }


def verify(scope, claims, apply, binary, grid=()):
    if not claims:
        return [], [], []
    tracks = defaultdict(list)
    for r in claims:
        tracks[r["topic"]].append(r)
    arcs = []
    reports = []
    queries = []
    expected = []
    checks = []
    signatures = []
    for topic, xs in tracks.items():
        slots = [r for r in xs if not r["revises"]]
        for a, b in itertools.pairwise(slots):
            if a["turn"] != b["turn"]:
                reports.append([a["id"], b["id"]])
        ordered = sorted(slots, key=lambda x: x["day"])
        following = {}
        for a, b in itertools.pairwise(ordered):
            following[a["id"]] = [b["id"]]
            arcs.append(["PRECEDES", a["id"], b["id"]])
        for r in xs:
            if r["revises"]:
                arcs.append(["SUPERSEDES", r["id"], r["revises"]])
            checks.append(req(r, xs))
            signatures.append(
                (
                    following.get(r["id"], []),
                    [r["revises"]] if r["revises"] else [],
                )
            )
        points = grid or sorted(
            {(r["day"], r["turn"] - j) for r in xs for j in (0, 1)}
            | {(r["day"], xs[-1]["turn"]) for r in xs}
        )
        prompts = [req(xs[-1], xs, d, k) for d, k in points]
        for (d, k), answer in zip(points, apply(prompts), strict=True):
            queries.append(
                {"subject": topic, "field": xs[0]["field"], "day": d, "known": k}
            )
            visible = [r for r in xs if r["day"] <= d and r["turn"] <= k]
            best = max(visible, key=lambda x: (x["day"], x["turn"]), default=None)
            assert answer[1][1][1] == ([best["id"]] if best else [])
            expected.append(
                [[best["day"], best["id"], "v/" + best["id"], best["text"]]]
                if best
                else []
            )
    for (admitted, (before, (revisions, _))), signature in zip(
        apply(checks), signatures, strict=True
    ):
        assert not admitted and (before, revisions) == signature
    request = "".join(json.dumps(p) + "\n" for p in [corpus(scope, claims), *queries])
    proc = subprocess.run(
        [str(binary)],
        input=request,
        text=True,
        capture_output=True,
        check=False,
        timeout=180,
    )
    if proc.returncode:
        raise RuntimeError((scope, proc.stderr[-500:]))
    head, *answers = map(json.loads, proc.stdout.splitlines())
    assert sorted(head["arcs"]) == sorted(arcs)
    assert head["counts"]["Claim"] == len(claims)
    for actual, want, q in zip(answers, expected, queries, strict=True):
        assert actual == want, (scope, q, actual, want)
    return head["arcs"], reports, [x[0][1] if x else "" for x in answers]


def control(apply, binary, out):
    rows = []
    for t, d, text in [
        (1, 1, "broken"),
        (3, 7, "working"),
        (5, 4, "fixed"),
        (6, 4, "unconfirmed"),
        (7, 4, "under repair"),
    ]:
        rows.append(
            {
                "scope": "test",
                "id": f"e{t}.0",
                "topic": "bike",
                "field": "status",
                "day": 730000 + d,
                "turn": t,
                "action": "status",
                "correction": t == 7,
                "text": text,
                "start": 0,
                "stop": len(text),
            }
        )
    xs = project(rows, apply)
    assert [r["turn"] for r in xs] == [1, 3, 5, 7]
    wrong = dict(xs[-1], turn=9, id="e9.0")
    for patch in (
        {},
        {"revises": "e7.0", "action": "paint"},
        {"topic": "lamp"},
        {"day": 730009},
        {"scope": "other"},
        {"turn": 6},
        {"revises": "e7.0", "correction": False},
    ):
        assert not apply([req(wrong | patch, xs)])[0][0]
    grid = [(730000 + d, k) for d in range(9) for k in range(9)]
    arcs, _, results = verify("test", xs, apply, binary, grid)
    assert dict(zip(grid, results))[(730005, 4)] == "e1.0"
    assert dict(zip(grid, results))[(730005, 5)] == "e5.0"
    assert dict(zip(grid, results))[(730005, 7)] == "e7.0"
    assert dict(zip(grid, results))[(730008, 7)] == "e3.0"
    (out / "control.json").write_text(
        json.dumps(
            {
                "edges": arcs,
                "reads": len(grid),
                "states": {x["id"]: x["text"] for x in xs},
            },
            indent=2,
        )
        + "\n"
    )


def build(work, out):
    folder = work / "graphs"
    folder.mkdir(exist_ok=True)
    stores = []
    links = []
    sample = defaultdict(dict)
    totals = Counter()
    with gate("clocks") as apply:
        control(apply, work / "dualprobe", out)
        for path in sorted((work / "dates").glob("*.json")):
            data = load(path)
            scope = path.stem
            totals.update(data["counts"])
            projection = {}
            for kind in ("local", "wide"):
                rows = [r for r in data["rows"] if r["local"] or kind == "wide"]
                claims = project(rows, apply)
                arcs, report, results = verify(scope, claims, apply, work / "dualprobe")
                byid = {r["id"]: r for r in claims}
                projection[kind] = {"arcs": arcs, "report": report}
                counts = Counter()
                for rel, a, b in arcs:
                    x, y = byid[a], byid[b]
                    cross = x["turn"] != y["turn"]
                    reversal = rel == "PRECEDES" and x["turn"] > y["turn"]
                    counts[rel] += 1
                    counts["cross"] += cross
                    counts["reversals"] += reversal
                    code = digest([scope, a, b])
                    if reversal or rel == "SUPERSEDES":
                        sample[rel][code] = [x, y]
                    links.append(
                        {
                            "scope": scope,
                            "kind": kind,
                            "id": code,
                            "relation": rel,
                            "source": a,
                            "target": b,
                            "cross": cross,
                            "reversal": reversal,
                        }
                    )
                stores.append(
                    {
                        "scope": scope,
                        "kind": kind,
                        "candidates": len(rows),
                        "claims": len(claims),
                        "reads": len(results),
                        "slots_before": counts["PRECEDES"],
                        "supersedes": counts["SUPERSEDES"],
                        "cross": counts["cross"],
                        "reversals": counts["reversals"],
                        "report": len(report),
                        "input_hash": sha(path),
                        "graph_hash": digest(projection[kind]),
                    }
                )
            (folder / path.name).write_text(json.dumps(projection))
            print(scope, flush=True)
    assert len(stores) == 200
    save(out / "graphs.csv", stores)
    save(out / "links.csv", links)
    (work / "sample.json").write_text(
        json.dumps({r: {k: m[k] for k in sorted(m)[:8]} for r, m in sample.items()})
    )
    (out / "counts.json").write_text(json.dumps(totals, indent=2) + "\n")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
