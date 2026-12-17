"""Verify and recompute the scoped retrieval study offline."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "notes/ai-generated/scoped"


def main():
    for line in (STUDY / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Digest mismatch for {name}")
    print("Verified frozen files", flush=True)
    for suite in [HERE.parent / "ordering", HERE]:
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(suite)], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(HERE / "analyze.py"), tmp], check=True)
        subprocess.run([sys.executable, str(HERE / "overlap.py"), tmp], check=True)
        for name in ("overlap.csv", "summary.csv", "by-question.csv", "timing.csv", "costs.csv"):
            if (Path(tmp) / name).read_bytes() != (STUDY / name).read_bytes():
                raise SystemExit(f"Different output for {name}")
            print("Verified", name)


if __name__ == "__main__":
    main()
