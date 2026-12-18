"""Offline integration check against the pinned local input and original labels."""

import json
import sys
from pathlib import Path

from temporal_overlay import build, correct


def verify(root, dest):
    try:
        build(root / "sources", dest)
    except FileExistsError:
        raise AssertionError("use a fresh output directory") from None
    try:
        build(root / "sources", dest)
    except FileExistsError:
        pass
    else:
        raise AssertionError("existing labels were overwritten")
    expected = {
        ("100K-01", 1): "8 weeks and 4 days",
        ("1M-18", 2): "47 days",
        ("10M-03", 2): "11 days",
    }
    total = 0
    for path in sorted(dest.glob("*/rubrics.json")):
        name = path.parent.name
        old = json.loads((root / "data" / name / "rubrics.json").read_text())
        new = json.loads(path.read_text())
        assert old.keys() == new.keys()
        for task, items in old.items():
            for i, (before, after) in enumerate(zip(items, new[task], strict=True), 1):
                total += 1
                if task != "temporal_reasoning" or (name, i) not in expected:
                    assert before == after
                    continue
                key = (name, i)
                fields = {
                    k
                    for k in before.keys() | after.keys()
                    if before.get(k) != after.get(k)
                }
                assert fields == (
                    {"rubric"}
                    if name == "10M-03"
                    else {"answer", "rubric", "calculation_required"}
                )
                assert before["rubric"][1:] == after["rubric"][1:]
                assert after["rubric"][0].endswith(": " + expected[key])
                assert expected[key] in after["answer"]
                for bad, reason in [
                    (after, "unexpected question"),
                    (before, "missing or ambiguous"),
                ]:
                    try:
                        correct(key, bad, [])
                    except ValueError as err:
                        assert reason in str(err)
                    else:
                        raise AssertionError(key)
                del expected[key]
    assert not expected and total == 2000
    print("Verified 3 edits and 1,997 unchanged probes. All questions unchanged.")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
