"""Count serialized evidence tokens, without history, question or answer."""

import subprocess
import sys
from pathlib import Path
from statistics import mean, median

from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load

from reading import print_page


def run(s, notes, out, gguf):
    assert (
        sha(gguf) == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"
    )
    verify(notes, out / "space", "seal.csv", "source-space")
    verify(notes, out / "extra", "seal.csv", "source-space/extra")
    graphs, _ = checks(notes)
    counts = {m: [] for m in ("prior", "fixed", "both", "activity")}
    with subprocess.Popen(
        [out / "tokenizer", gguf], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        for path in sorted((out / "space/pack").glob("*.json")):
            bank = bank_for(s / "event-spans-v1", path.stem, graphs[path.stem])
            final = load(out / "extra/pack" / path.name)
            for name, page in load(path).items():
                for m, p in (
                    ("prior", {"rows": page["source"], "mode": "usual"}),
                    ("fixed", page["fixed"]),
                    ("both", page["both"]),
                    ("activity", final[name]["Pair"]),
                ):
                    body, _ = print_page(bank, p["rows"], p["mode"], 32000)
                    payload = body.encode()
                    proc.stdin.write(str(len(payload)).encode() + b"\n" + payload)
                    proc.stdin.flush()
                    counts[m].append(int(proc.stdout.readline()))
            print(path.stem, flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    result = []
    for m, nums in counts.items():
        assert len(nums) == 2000
        diffs = [n - x for n, x in zip(nums, counts["prior"], strict=True)]
        result.append(
            {
                "method": m,
                "packets": len(nums),
                "mean": mean(nums),
                "median": median(nums),
                "max": max(nums),
                "delta": mean(diffs),
                "larger": sum(x > 0 for x in diffs),
                "over8192": sum(x > 8192 for x in nums),
            }
        )
    save(out / "token-cost.csv", result)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
