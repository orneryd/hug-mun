#!/bin/sh
# Use a private output directory. Keep generated Lean objects outside Git.
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to an empty private build directory}"
test -d "$LEAN_PATH"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Admission.olean" Admission.lean
lean -DwarningAsError=true Main.lean
lean -DwarningAsError=true Check.lean > "$LEAN_PATH/axioms.log"
cat "$LEAN_PATH/axioms.log"
python3 - "$LEAN_PATH/axioms.log" <<'PY'
import re
import sys
from pathlib import Path
names = re.findall(r'^theorem (\w+)', Path("Admission.lean").read_text(), re.M)
lines = Path(sys.argv[1]).read_text().splitlines()
assert len(lines) == len(names) == 16
for name, line in zip(names, lines):
    prefix = f"'Admission.{name}' depends on axioms: ["
    assert line.startswith(prefix) and line.endswith("]"), line
    assert set(line[len(prefix):-1].split(", ")) <= {"Classical.choice", "Quot.sound", "propext"}, line
PY
