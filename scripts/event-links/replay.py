"""Replay numeric scoring from the captured graph and prior rankings."""

import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluate import HERE, OUT

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = HERE.parents[1]
    for line in (OUT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        file = (root / name).resolve()
        if not file.is_relative_to(root) or sha256(file.read_bytes()).hexdigest() != digest:
            raise SystemExit("Changed file " + name)
    subprocess.run([sys.executable, str(HERE.parent / "ledger/replay.py")], check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE)], check=True)
    with TemporaryDirectory() as folder:
        for name in ("evaluate", "chain"):
            subprocess.run([sys.executable, str(HERE / (name + ".py")), folder], check=True)
        for name in ("by-question.csv", "summary.csv", "chains.csv", "chain-questions.csv"):
            if (Path(folder) / name).read_bytes() != (OUT / name).read_bytes():
                raise SystemExit("Changed result " + name)
            print("Verified event links", name)
