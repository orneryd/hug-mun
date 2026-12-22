"""Test the unchanged experimental generate handler, including mid-draft revisions."""

import json
import os
import sys
from collections import Counter
from pathlib import Path

from host import graph


def run(out, model, smoke):
    os.environ["NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED"] = "true"
    paths = sorted((out / (model.stem + "-typed")).glob("fiction-*.json"))
    assert len(paths) == 54
    total = Counter()
    dest = out / (model.stem + ("-smoke.jsonl" if smoke else "-live.jsonl"))
    with dest.open("w" if smoke else "x") as f:
        for j, source in enumerate(paths):
            _, stage, key = source.stem.split("-")
            modes = ["raw", "live"]
            if not j:
                modes += ["change", "revoke"]
            for mode in modes:
                with graph(out, model, source) as call:
                    r = call(0, mode)
                if smoke:
                    print(mode, r, flush=True)
                print(json.dumps([stage, key, r]), file=f, flush=True)
                if mode == "revoke":
                    assert r["revoked"] and "text" not in r
                elif mode == "change":
                    assert (
                        r["data"]["attempts"] == 2
                        and r["text"] == 'Status "Z8???" ["revision"]'
                    )
                else:
                    outcome = r["data"]["result"]
                    total[mode, outcome] += 1
                    if outcome == "facts":
                        assert r["walks"] >= 3 and r["steps"] >= 5
                        assert r["data"]["rows"][0]["citation"]["source"] == key
            if smoke:
                break
    print(model.stem, total)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), "smoke" in sys.argv)
