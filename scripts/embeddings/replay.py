"""Verify frozen inputs and reproduce all evidence tables offline."""

import csv
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from compare import HERE, MODELS, SPLITS, STUDY, main, read, score


def verify_scan():
    records = {s: json.loads((STUDY / (s + ".json")).read_text()) for s in SPLITS}
    refs = {s: read(s, "references") for s in SPLITS}
    expected = {(s, m, q) for s in SPLITS for m in MODELS for q in range(70)}
    with (STUDY / "exact.csv").open() as f:
        for r in csv.DictReader(f):
            s, m, q = r["split"], r["model"], int(r["q"]) - 1
            expected.remove((s, m, q))
            ref = refs[s][q]
            assert int(r["ambiguous"]) == int(ref["ambiguous"])
            a, b = json.loads(r["found"]), json.loads(r["exact"])
            assert len(b) == len(set(b)) == 40 and a == records[s][q]["hits"][m][2]
            assert len(set(a) & set(b)) == int(r["overlap"])
            for k, v in (("found", a), ("exact", b)):
                assert score(ref["groups"], set(v))[:2] == (
                    int(r[k + "_hits"]),
                    int(r[k + "_complete"]),
                )
    assert not expected


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = HERE.parents[1]
    for line in (STUDY / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit("Changed file " + name)
    subprocess.run([sys.executable, str(HERE.parent / "query/replay.py")], check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE)], check=True)
    verify_scan()
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
        for name in ("summary.csv", "by-question.csv"):
            assert (Path(tmp) / name).read_bytes() == (STUDY / name).read_bytes()
            print("Verified embedding study", name)
