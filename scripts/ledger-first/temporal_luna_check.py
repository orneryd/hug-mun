"""Local-only replication of the serial classifier and verification of matched arms."""

import os
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from clauses import NOTES, csv_rows
from reader import digest, load
from temporal_classify import run
from temporal_evaluate import CORRECTED, pickup

ARMS = ("rules", "qwen", "luna")


def serial(root, lab):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    import api

    with (
        TemporaryDirectory(dir=lab) as tmp,
        patch.object(api, "Client", return_value=None),
        patch.dict(os.environ, ALLOW_LUNA="yes"),
    ):
        dest = Path(tmp) / "luna"
        dest.mkdir()
        (dest / "cache").symlink_to(lab / "luna" / "cache", target_is_directory=True)
        # A cache miss raises immediately because there is no transport.
        run(root, Path(tmp), "luna")
        records = list(dest.glob("*.json"))
        assert len(records) == 100
        for p in records:
            assert load(p) == load(lab / "luna" / p.name)
    print("745 cache hits reproduced 100 serial records")


def paired(lab):
    original = NOTES / "temporal-ingest"
    for name in (
        "classification",
        "coverage",
        "grades",
        "misses",
        "exposure",
        "comparisons",
    ):
        rows = list(csv_rows(lab / (name + ".csv")))
        previous = list(csv_rows(original / (name + ".csv")))
        assert [r for r in rows if r["arm"] != "luna"] == previous, name
    for arm in ARMS[:2]:
        assert (lab / arm / "trace.csv").read_bytes() == (
            original / (arm + "-trace.csv")
        ).read_bytes()
    inspection = list(csv_rows(lab / "role-check.csv"))
    assert [{k: v for k, v in r.items() if k != "luna"} for r in inspection] == list(
        csv_rows(original / "role-check.csv")
    )
    assert len(inspection) == 24
    results = {(r["name"], r["arm"]): r for r in csv_rows(lab / "grades.csv")}
    answer_map = {}
    grade_map = {}
    assert len(results) == 66
    for name, arm, data in pickup(lab, ARMS):
        r = results.pop((name, arm))
        saved = load(lab / "answers" / (digest(data) + ".json"))
        assert len(data["evidence"]) <= 16000
        assert saved["finish"] == r["finish"] == "stop"
        assert r["packet"] == digest(data["evidence"])
        assert r["answer_hash"] == digest(saved["text"])
        assert answer_map.setdefault(digest(data), r["answer_hash"]) == r["answer_hash"]
        assert (name in CORRECTED) == bool(int(r["changed_label"]))
        if name not in CORRECTED:
            assert r["original"] == r["corrected"]
        for version in ("original", "corrected"):
            key = (name, r["answer_hash"], version)
            assert grade_map.setdefault(key, r[version]) == r[version]
    assert not results
    print(len(answer_map), "unique reader inputs")
    for arm in ARMS:
        rows = [r for r in csv_rows(lab / "grades.csv") if r["arm"] == arm]
        assert len(rows) == 22
        print(
            arm,
            "role matches",
            sum(r["codex"] == r[arm] for r in inspection),
            "scores",
            [sum(float(r[k]) for r in rows) for k in ("original", "corrected")],
            "endings",
            Counter(r["finish"] for r in rows),
        )


if __name__ == "__main__":
    if sys.argv[1] == "serial":
        serial(*map(Path, sys.argv[2:]))
    else:
        assert sys.argv[1] == "paired"
        paired(Path(sys.argv[2]))
