#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Occurrence.olean" -c "$LEAN_PATH/Occurrence.c" Occurrence.lean
lean -DwarningAsError=true -c "$LEAN_PATH/OccurrenceMain.c" OccurrenceMain.lean
lean -DwarningAsError=true CheckOccurrence.lean > "$LEAN_PATH/occurrence-axioms.txt"
leanc -O2 -o "$LEAN_PATH/occurrence" "$LEAN_PATH/Occurrence.c" "$LEAN_PATH/OccurrenceMain.c"
python3 - "$LEAN_PATH/occurrence-axioms.txt" <<'PY'
from pathlib import Path
import re
import sys

proofs = re.findall(r"^theorem (\w+)", Path("Occurrence.lean").read_text(), re.M)
lines = Path(sys.argv[1]).read_text().splitlines()
if len(set(proofs)) != 18:
    raise ValueError("Unexpected theorem inventory")
for name, line in zip(proofs, lines, strict=True):
    if line == f"'Occurrence.{name}' does not depend on any axioms":
        continue
    prefix = f"'Occurrence.{name}' depends on axioms: ["
    if not line.startswith(prefix) or not line.endswith("]"):
        raise ValueError(line)
    if set(line[len(prefix):-1].split(", ")) - {"Classical.choice", "Quot.sound", "propext"}:
        raise ValueError(line)
PY
