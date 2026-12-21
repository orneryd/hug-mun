"""Run the frozen panel sequentially with independent database instances."""

import sys, os, json, resource, subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "assistant-transfer"))
import qwen

out = Path(sys.argv[1]).resolve()
os.environ["NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED"] = "true"


def run(arm):
    log = out / (arm + ".log")
    with log.open("w") as f:
        subprocess.run(
            [
                "/usr/bin/time",
                "-l",
                out / "driver",
                arm,
                out / arm,
                root / "panel.jsonl",
            ],
            stdout=f,
            stderr=subprocess.STDOUT,
            check=True,
            cwd=root,
        )
    rows = [
        json.loads(t[4:]) for t in log.read_text().splitlines() if t.startswith("OBS ")
    ]
    print(arm, len(rows), flush=True)
    assert len(rows) == 48
    return rows


with qwen.server(sys.argv[2], out, "stock"):
    rows = run("qwen") + run("qwen-filter")
print(
    "Qwen peak child",
    resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
    flush=True,
)
for arm in ["2", "8", "8-once", "2-once"]:
    rows.extend(run(arm))
(out / "observations.jsonl").write_text(
    "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
)
