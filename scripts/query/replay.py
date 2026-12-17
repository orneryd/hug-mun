"""Recompute the paired results without database or model downloads."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "notes/ai-generated/query"


def main():
    for line in (STUDY/"SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = (ROOT/name).resolve()
        if not path.is_relative_to(ROOT) or sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Changed file {name}")
    subprocess.run([sys.executable, str(HERE.parent/"length/replay.py")], check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE)], check=True)
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([sys.executable, str(HERE/"evaluate.py"), folder], check=True)
        for name in ("summary.csv", "checks.csv", "recovery.csv", "by-question.csv"):
            if (Path(folder)/name).read_bytes() != (STUDY/name).read_bytes():
                raise SystemExit(f"Changed result {name}")
            print("Verified keyword study", name)


if __name__ == "__main__":
    main()
