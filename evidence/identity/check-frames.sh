#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Frames.olean" -c "$LEAN_PATH/Frames.c" Frames.lean
lean -DwarningAsError=true -c "$LEAN_PATH/FrameMain.c" FrameMain.lean
lean -DwarningAsError=true CheckFrames.lean > "$LEAN_PATH/frames-axioms.txt"
leanc -O2 -o "$LEAN_PATH/frames" "$LEAN_PATH/Frames.c" "$LEAN_PATH/FrameMain.c"
python3 - "$LEAN_PATH/frames-axioms.txt" <<'PY'
from pathlib import Path
import re
import sys

proofs = re.findall(r"^theorem (\w+)", Path("Frames.lean").read_text(), re.M)
lines = Path(sys.argv[1]).read_text().splitlines()
if len(set(proofs)) != 13:
    raise ValueError("Unexpected theorem inventory")
for name, line in zip(proofs, lines, strict=True):
    prefix = f"'Frames.{name}' depends on axioms: ["
    if not line.startswith(prefix) or not line.endswith("]"):
        raise ValueError(line)
    if set(line[len(prefix):-1].split(", ")) - {"Classical.choice", "Quot.sound", "propext"}:
        raise ValueError(line)
PY
