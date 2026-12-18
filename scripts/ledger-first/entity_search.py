"""Run the embedded probe in isolation and cache all rankings before scoring."""

import json
import subprocess
import sys
from pathlib import Path

from measure import sha
from reader import load


def search(work):
    folder = work / "ranked"
    folder.mkdir(exist_ok=True)
    binary = work / "probe"
    fingerprint = sha(binary)
    for path in sorted((work / "inputs").glob("*.json")):
        dest = folder / path.name
        sig = [sha(path), fingerprint]
        if not dest.exists():
            with (
                path.open() as source,
                (folder / (path.stem + ".log")).open("w") as log,
            ):
                result = subprocess.run(
                    [str(binary)],
                    stdin=source,
                    stdout=subprocess.PIPE,
                    stderr=log,
                    timeout=180,
                    check=True,
                )
            rows = json.loads(result.stdout)
            assert len(rows) == 20
            dest.write_text(json.dumps({"sig": sig, "rows": rows}))
        assert load(dest)["sig"] == sig
        print(path.stem, flush=True)


if __name__ == "__main__":
    search(Path(sys.argv[1]))
