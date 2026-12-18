"""Replay every report's ordered offsets in Lean, without exporting raw text."""

import json
import subprocess
import sys
from pathlib import Path

from epoch_trial import LEAN
from joint_refs import assertions
from reader import load


def check(root, lab):
    reports = 0
    pieces = 0
    path = lab / "offsets.jsonl"
    with path.open("w") as out:
        for scope in sorted(
            {k.rsplit("-", 1)[0] for k in load(lab / "guarded/packets.json")}
        ):
            for t, text in load(root / "inputs" / (scope + ".json")):
                spans = [[x["lo"], x["hi"]] for x in assertions(scope, [(t, text)])]
                reports += 1
                pieces += len(spans)
                print(json.dumps([len(text), spans]), file=out)
    with path.open() as records:
        result = subprocess.run(
            ["lean", "--run", str(LEAN.with_name("JointSpans.lean"))],
            stdin=records,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise ValueError(result.stdout + result.stderr)
    assert json.loads(result.stdout) == [reports, pieces] == [163559, 485456]
    print(reports, pieces)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
