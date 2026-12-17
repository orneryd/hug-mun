"""Recompute the label-based comparisons from the saved graph observations."""

import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from evaluate_ledger import HERE, STUDY

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = HERE.parents[1]
    for line in (STUDY / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit("Changed file " + name)
    subprocess.run([sys.executable, str(HERE.parent / "feedback/replay.py")], check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE)], check=True)
    with tempfile.TemporaryDirectory() as folder:
        for script in ("evaluate_ledger.py", "diagnose.py"):
            subprocess.run([sys.executable, str(HERE / script), folder], check=True)
        for name in ("summary.csv", "by-question.csv", "oracle.csv"):
            if (Path(folder) / name).read_bytes() != (STUDY / name).read_bytes():
                raise SystemExit("Changed result " + name)
            print("Verified ledger study", name)
