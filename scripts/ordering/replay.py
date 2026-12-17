"""Reproduce and compare the frozen report without database or inference downloads."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "notes/ai-generated/ordering"


def main():
    for line in (STUDY / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        p = (ROOT / name).resolve()
        if not p.is_relative_to(ROOT) or sha256(p.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Digest mismatch for {name}")
    print("Study hashes verified", flush=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE)], check=True)
    with tempfile.TemporaryDirectory() as folder:
        for step in ["score.py", "diagnose.py"]:
            subprocess.run([sys.executable, str(HERE / step), folder], check=True)
        for name in ("by-question.csv", "summary.csv", "diagnostic.csv"):
            if (STUDY / name).read_bytes() != (Path(folder) / name).read_bytes():
                raise SystemExit(f"Replay differs for {name}")
            print("Exact match", name)


if __name__ == "__main__":
    main()
