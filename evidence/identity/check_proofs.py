"""Audit theorem inventory and reject any additional axioms."""

import re
import sys
from pathlib import Path

proofs = re.findall(
    r"^theorem (\w+)", Path(sys.argv[2] + ".lean").read_text(), re.MULTILINE
)
lines = Path(sys.argv[1]).read_text().splitlines()
if len(set(proofs)) != int(sys.argv[4]):
    raise ValueError("Unexpected theorem inventory")
for name, line in zip(proofs, lines, strict=True):
    if line == f"'{sys.argv[3]}.{name}' does not depend on any axioms":
        continue
    prefix = f"'{sys.argv[3]}.{name}' depends on axioms: ["
    if not line.startswith(prefix) or not line.endswith("]"):
        raise ValueError(line)
    if set(line[len(prefix) : -1].split(", ")) - {
        "Classical.choice",
        "Quot.sound",
        "propext",
    }:
        raise ValueError(line)
