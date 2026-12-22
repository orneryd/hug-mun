"""Verify the private paired maps against the full immutable source prompt sequence."""
import runpy
import sys
from pathlib import Path

tree = Path(__file__).resolve().parents[1] / "activity-tree"
runpy.run_path(str(tree / "freeze.py"))["freeze"](*map(Path, sys.argv[1:4]), histories=sys.argv[4:] or ("07","17"), include_legacy=False)
