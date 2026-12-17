"""Project candidates through a constrained history in an isolated embedded store."""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from run import SPLITS, infer, request, select, source
from ten import dataset


def cases(regular, large):
    for split in SPLITS:
        yield from source(split, regular / split / "data.parquet")
    yield from select("10M", dataset(large))


def plan(groups):
    stmts = [
        "CREATE CONSTRAINT active_version FOR (r:Report) REQUIRE temporal.epoch(r.begins,r.ends) GROUP BY r.track"
    ]
    expected = []
    for key, hits in groups.items():
        assert re.fullmatch("(500K|1M|10M)-[0-9]{2}-[12]", key)
        ordered = sorted(hits[:3], key=lambda h: h[1])
        for j, (tag, at, _) in enumerate(ordered):
            assert tag in ("A", "B", "C") and type(at) is int
            end = f",ends:{ordered[j + 1][1]}" if j + 1 < len(ordered) else ""
            stmts.append(
                f"CREATE (:Report {{track:'{key}',tag:'{tag}',begins:{at}{end}}})"
            )
        if ordered:
            expected.append([key, ordered[-1][0]])
    stmts.append(
        "// "
        + json.dumps(sorted(expected), separators=(",", ":"))
        + "\nMATCH (r:Report) WHERE r.ends IS NULL RETURN r.track,r.tag ORDER BY r.track"
    )
    return ";\n".join(stmts) + ";\n"


def query(groups, probe):
    with tempfile.TemporaryDirectory() as temp:
        f = Path(temp) / "point.cypher"
        f.write_text(plan(groups))
        p = subprocess.run(
            [str(probe.resolve()), str(f)], text=True, capture_output=True, check=True
        )
    rows = re.findall(r"^\d+ (\[.*\])", p.stdout, re.MULTILINE)
    assert len(rows) == 1
    return dict(json.loads(rows[0]))


def run(regular, large, probe, work):
    candidates = {
        key: (q["question"], hits) for key, q, _, hits in cases(regular, large)
    }
    assert len(candidates) == 160
    groups = {key: hits for key, (_, hits) in candidates.items()}
    db = query(groups, probe)
    print(len(db), "rows returned", flush=True)
    for i, (key, (text, hits)) in enumerate(candidates.items()):
        selected = [hit for hit in hits if hit[0] == db.get(key)]
        assert len(selected) == int(bool(hits))
        f = work / f"{key}-point.json"
        body = request(text, selected, True)
        if not f.exists():
            res = infer(body)
            with f.open("x") as out:
                json.dump(dict(res, selected=db.get(key, "?")), out)
        if i % 20 == 0:
            print(key, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
