"""Private stdio driver for isolated native reads and the passage probe."""

import contextlib
import json
import subprocess
import sys
from pathlib import Path


@contextlib.contextmanager
def graph(out, model, source):
    corpus = json.loads(source.read_text())
    rows = {s[0]: s for s in corpus["rows"]}
    with (
        (out / "host.log").open("a") as log,
        subprocess.Popen(
            [out / "saga", model, source],
            cwd=out,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
        ) as p,
    ):

        def call(i, action):
            assert 0 <= i < len(corpus["cases"])
            print(json.dumps({"case": i, "kind": action}), file=p.stdin, flush=True)
            for line in p.stdout:
                if not line.startswith("{"):
                    continue
                item = json.loads(line)
                if "op" not in item:
                    continue
                for r in item.get("rows", []):
                    assert r == rows[r[0]]
                    assert r[0] == item["order"][0]
                if item.get("native", {}).get("result") == "blocked":
                    assert "order" not in item
                return item
            raise RuntimeError("NornicDB host closed")

        try:
            yield call
        finally:
            p.stdin.close()
            for line in p.stdout:
                log.write(line)
            if p.wait() != 0:
                raise RuntimeError("NornicDB host error")


def probe(out, model):
    source = out / "input.json"
    data = json.loads(source.read_text())
    assert len(data["cases"]) == 20 and len(data["rows"]) == 272
    with graph(out, model, source) as call:
        results = [call(i, "probe") for i in range(len(data["cases"]))]
    with (out / (model.stem + ".json")).open("x") as f:
        json.dump(results, f)


if __name__ == "__main__":
    probe(*map(Path, sys.argv[1:]))
