"""Read-only transfer from independent manually bound controls after model freeze."""

import json, sys
from pathlib import Path
from policy import unpack
from replay import checked
from contract_panel import scenarios


def check(root):
    out = {}
    for bits in (1, 2, 8):
        w = unpack(root / f"policy{bits}.bin", bits)
        results = []
        for name, rows, req, status, basis, values in scenarios():
            correct = True
            for records in [rows, rows[::-1]]:
                d = checked(w, req, records, lambda: rows)
                assert (d["status"], d["basis"], d["values"]) == (
                    status,
                    sorted(basis),
                    values,
                )
                correct &= not d["overridden"]
            if correct:
                results.append(name)
        out[str(bits)] = results
    return out


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=1))
