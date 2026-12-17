"""Replay a completed condition using the frozen full-suite dispatcher."""

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
from finish import finish
from paired import METHODS
from summary import load, summarize


def collect(root, base, output, method):
    assert method in METHODS[1:]
    folder = root if method == "hybrid" else root / method
    export = output / method
    assert len(list((folder / "data").glob("*/[0-9][0-9].json"))) == 2000
    assert all(
        (folder / (stage + ".status")).read_text().strip() == "0"
        for stage in ("answer", "judge")
    )
    with sqlite3.connect(f"file:{folder}/meter.sqlite?mode=ro", uri=True) as db:
        assert db.execute("pragma integrity_check").fetchone() == ("ok",)
        assert not db.execute(
            "select count(*) from calls where status='open'"
        ).fetchone()[0]
        cost = db.execute("select sum(cost)/1e6 from calls").fetchone()[0]
        assert cost <= (15 if method == "hybrid" else 9.5)
        rows = db.execute(
            "select count(*),count(distinct name) from calls where status in ('ok','incomplete')"
        ).fetchone()
        assert rows[0] == rows[1]
    finish(folder, base / "upstream", export)
    summary = summarize(load(export / "scores.csv"))
    (export / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(method, summary["combined"]["percent"], cost, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    collect(*map(Path, sys.argv[1:4]), sys.argv[4])
