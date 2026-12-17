"""Replay the three deterministic choices using only ranked ordinal positions."""

import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def materialize(records):
    statements = [
        "CREATE CONSTRAINT by_track FOR (h:Hit) REQUIRE temporal.epoch(h.begins,h.ends) GROUP BY h.track"
    ]
    newest = []
    ranked = []
    for rec in records:
        key = rec["case"]
        assert re.fullmatch("(500K|1M|10M)-[0-9]{2}-[12]", key)
        seq = rec["chronological"]
        pos = dict(zip("ABCDEF", map(int, rec["positions"].split())))
        assert "".join(sorted(pos, key=pos.get)) == seq
        assert rec["cues"] == "".join(tag for tag in seq if tag in rec["cues"])
        for track, path in [("all", seq), ("cue", rec["cues"])]:
            if not path:
                continue
            group = key + "-" + track
            for j, tag in enumerate(path):
                end = f",ends:{pos[path[j + 1]]}" if j + 1 < len(path) else ""
                statements.append(
                    f"CREATE (:Hit {{track:'{group}',begins:{pos[tag]},tag:'{tag}'{end}}})"
                )
            newest.append([group, path[-1]])
            if "A" in path:
                ranked.append([group, "A"])
    for expected, condition in [(newest, "h.ends IS NULL"), (ranked, "h.tag='A'")]:
        statements.append(
            "// "
            + json.dumps(sorted(expected), separators=(",", ":"))
            + "\nMATCH (h:Hit) WHERE "
            + condition
            + " RETURN h.track,h.tag ORDER BY h.track"
        )
    return ";\n".join(statements) + ";\n", len(newest), len(ranked)


def check(file, probe):
    with file.open() as f:
        text, count, first = materialize(csv.DictReader(f))
    with tempfile.TemporaryDirectory() as tmp:
        query = Path(tmp) / "choice.cypher"
        query.write_text(text)
        run = subprocess.run(
            [str(probe.resolve()), str(query)],
            capture_output=True,
            text=True,
            check=False,
        )
        if run.returncode:
            raise RuntimeError(run.stdout[:500] + run.stderr[-180:])
        assert len(re.findall(r"^\d+ \[", run.stdout, re.MULTILINE)) == 2
    print(count, "latest and", first, "rank-A rows verified")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
