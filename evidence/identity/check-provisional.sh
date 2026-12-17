#!/bin/sh
# Build admission, identity and revision proofs, then check the executable.
set -eu
cd "$(dirname "$0")"
sh check-minimum.sh
lean -DwarningAsError=true -o "$LEAN_PATH/Provisional.olean" Provisional.lean
lean -DwarningAsError=true Graph.lean
lean -DwarningAsError=true CheckProvisional.lean > "$LEAN_PATH/provisional-axioms.txt"
cat "$LEAN_PATH/provisional-axioms.txt"
python3 - "$LEAN_PATH/provisional-axioms.txt" <<'PY'
from pathlib import Path
import re
import sys

proofs = re.findall(r"^theorem (\w+)", Path("Provisional.lean").read_text(), re.M)
lines = Path(sys.argv[1]).read_text().splitlines()
if len(set(proofs)) != 19:
    raise ValueError("Unexpected theorem inventory")
for name, line in zip(proofs, lines, strict=True):
    prefix = f"'Provisional.{name}' depends on axioms: ["
    if not line.startswith(prefix) or not line.endswith("]"):
        raise ValueError(line)
    if set(line[len(prefix):-1].split(", ")) - {"Classical.choice", "Quot.sound", "propext"}:
        raise ValueError(line)
PY
