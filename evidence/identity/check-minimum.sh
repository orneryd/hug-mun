#!/bin/sh
# Build the existing admission dependency plus the executable resolver and its checks.
set -eu
cd "$(dirname "$0")"
sh check.sh
lean -DwarningAsError=true -o "$LEAN_PATH/Minimum.olean" Minimum.lean
lean -DwarningAsError=true Resolve.lean
lean -DwarningAsError=true CheckMinimum.lean > "$LEAN_PATH/minimum-axioms.txt"
cat "$LEAN_PATH/minimum-axioms.txt"
python3 - "$LEAN_PATH/minimum-axioms.txt" <<'PY'
from pathlib import Path
import re
import sys

proofs = re.findall(r"^theorem (\w+)", Path("Minimum.lean").read_text(), re.M)
lines = Path(sys.argv[1]).read_text().splitlines()
if len(set(proofs)) != 21:
    raise ValueError("Unexpected theorem inventory")
for name, line in zip(proofs, lines, strict=True):
    prefix = f"'Minimum.{name}' depends on axioms: ["
    if not line.startswith(prefix) or not line.endswith("]"):
        raise ValueError(line)
    if set(line[len(prefix):-1].split(", ")) - {"Classical.choice", "Quot.sound", "propext"}:
        raise ValueError(line)
PY
