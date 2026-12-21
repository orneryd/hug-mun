"""Run separate processes to keep each native plugin's model immutable."""

import os, sys, json, subprocess, resource
from pathlib import Path

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parent / "assistant-transfer"))
import qwen

out = Path(sys.argv[1]).resolve()
os.environ["NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED"] = "true"
panel = Path(sys.argv[3]).resolve()


def run(arm):
    log = out / (panel.stem + "-" + arm + ".log")
    with log.open("w") as f:
        subprocess.run(
            [
                "/usr/bin/time",
                "-l",
                str(out / "driver"),
                arm,
                str(out / arm),
                str(panel),
            ],
            stdout=f,
            stderr=subprocess.STDOUT,
            check=True,
            cwd=base,
        )
    records = [
        json.loads(t[4:]) for t in log.read_text().splitlines() if t.startswith("OBS ")
    ]
    print(arm, len(records), flush=True)
    return records


with qwen.server(sys.argv[2], out, "stock"):
    records = run("qwen") + run("qwen-rag")
print("peak child bytes", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
for arm in ["8", "2", "2-once", "8-once"]:
    records += run(arm)
(out / (panel.stem + "-observations.jsonl")).write_text(
    "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in records)
)
