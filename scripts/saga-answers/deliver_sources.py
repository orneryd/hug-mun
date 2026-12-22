"""No scoring inputs here. Consume every frozen int8 result with its original source."""

import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np


def verify(out, model):
    root = out / "handoff"
    stats = Counter()
    for source in sorted(root.glob("*.rows")):
        scope = source.stem
        idx = json.loads(source.with_suffix(".json").read_bytes())["records"]
        fees = []
        with source.open("rb") as src:
            for offset, size, digest in idx.values():
                assert src.tell() == offset
                assert hashlib.sha256(src.read(size)).hexdigest() == digest
                fees.append(size)
            assert not src.read(1)
        with np.load(out / "orders" / (scope + ".npz")) as z:
            orders = [z[f"{i}_int8"].tolist() for i in range(20)]
        result = subprocess.run(
            [out / "saga", model, "deliver", source],
            input="".join(json.dumps(q) + "\n" for q in orders),
            text=True,
            stdout=subprocess.PIPE,
            check=True,
        )
        for order, r in zip(
            orders, map(json.loads, result.stdout.splitlines()), strict=True
        ):
            assert r == {
                "checked": len(order),
                "sources": len(fees),
                "bytes": sum(fees[i] for i in order),
            }
            stats.update(questions=1, returned=r["checked"], bytes=r["bytes"])
        stats.update(histories=1, sources=len(fees))
        print(scope, flush=True)
    assert stats["histories"] == 100 and stats["questions"] == 2000
    print(stats)
    (out / "delivery.json").write_text(json.dumps(stats) + "\n")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
