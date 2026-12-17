"""Launch a supplementary reader or judge with one shared SQLite cap per condition."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
import answer
import api
import judge
from arms import ARMS


def run(root, upstream, name, phase):
    if name not in ARMS or phase not in ("answer", "judge"):
        raise ValueError("Unplanned run")
    api.CAP = 9_500_000
    assert api.CAP * len(ARMS) + 6_000_000 + 15_000_000 <= 50_000_000
    if phase == "answer":
        answer.run(root / name, 12)
    else:
        judge.run(root / name, upstream, 36)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
