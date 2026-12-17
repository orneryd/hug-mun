"""Verify both paired experiments offline, including historical controls."""

import csv
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from transfer import HERE, OUTPUT, STUDY


def history():
    with (STUDY / "by-question.csv").open() as stream:
        expected = {
            (r["split"], r["mode"], r["q"], r["model"]): r["complete"]
            for r in csv.DictReader(stream)
            if r["stage"] == "packed" and r["policy"] == "feedback"
        }
    for prefix, n in (("", 32), ("check-", 6)):
        with (OUTPUT / (prefix + "by-question.csv")).open() as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 272 * n
        for row in rows:
            key = tuple(row[k] for k in ("split", "mode", "q", "model"))
            assert row["prior"] == expected[key]
            assert int(row["cap"]) <= int(row["old_cap"]) and int(row["chars"]) <= 20000


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = HERE.parents[1]
    for line in (OUTPUT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit("Changed file " + name)
    subprocess.run([sys.executable, str(HERE.parent / "embeddings/replay.py")], check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE)], check=True)
    history()
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([sys.executable, str(HERE / "evaluate_transfer.py"), folder], check=True)
        for name in ("by-question.csv", "summary.csv", "check-by-question.csv", "check-summary.csv"):
            if (Path(folder) / name).read_bytes() != (OUTPUT / name).read_bytes():
                raise SystemExit("Changed result " + name)
            print("Verified feedback study", name)
