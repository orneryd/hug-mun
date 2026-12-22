"""Local Linux ACE in a disposable network-isolated container per shard."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IMAGE = "debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c"


def run(runtime, out, workers, expanded=False):
    units = json.loads((out / "units.json").read_text())
    assert all(s.strip() == s and "\n" not in s for s in units)
    cache = out / ("expanded" if expanded else "raw")
    cache.mkdir(exist_ok=True)

    def job(start):
        batch = units[start : start + 100]
        name = cache / str(start)
        if not name.exists():
            cmd = [
                "docker",
                "run",
                "--rm",
                "--pull=never",
                "--network",
                "none",
                "--platform",
                "linux/amd64",
                "--read-only",
                "--tmpfs",
                "/tmp:rw,exec,size=16m",
                "--user",
                "65534:65534",
                "--cap-drop=ALL",
                "-i",
                "-e",
                "LANG=C.UTF-8",
                "-v",
                str(runtime) + ":/erg:ro",
                "-w",
                "/erg",
                IMAGE,
                "./ace-0.9.34/ace",
                "-g",
                "erg-2018-x86-64-0.9.34.dat",
                "-T",
                "-n",
                "2",
                "--max-chart-megabytes=48",
                "--max-unpack-megabytes=16",
            ]
            if expanded:
                cmd[-2:] = [
                    "--max-chart-megabytes=96",
                    "--max-unpack-megabytes=128",
                    "--ubertagging=0.01",
                ]
            with name.with_suffix(".log").open("wb") as log:
                r = subprocess.run(
                    cmd,
                    input=("\n".join(batch) + "\n").encode(),
                    stdout=subprocess.PIPE,
                    stderr=log,
                    check=True,
                )
            name.write_bytes(r.stdout)
        groups = []
        for line in name.read_text().splitlines():
            if line.startswith(("SENT: ", "SKIP: ")):
                groups.append([line[6:], []])
            elif line.startswith("[ LTOP:"):
                groups[-1][1].append(line)
            elif line.strip():
                raise ValueError(("unrecognized line", start))
        assert [t for t, _ in groups] == batch, (start, len(batch), len(groups))
        assert all(len(x) <= 2 for _, x in groups)
        print(start, len(groups), sum(bool(x) for _, x in groups), flush=True)
        return [x for _, x in groups]

    with ThreadPoolExecutor(workers) as pool:
        rows = [x for group in pool.map(job, range(0, len(units), 100)) for x in group]
    (out / ("expanded.json" if expanded else "mrs.json")).write_text(json.dumps(rows))


if __name__ == "__main__":
    run(
        Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), "--expanded" in sys.argv
    )
