"""Rebuild the exact union before looking at any answer keys."""

import sys
from pathlib import Path

import numpy as np
from build_activity import write
from dialogue_pack import chats
from inventory import addresses
from read_events import load


def run(s, x, y, b, out):
    name = "100K-15"
    file = name + ".json"
    _, ts, _ = next(row for row in chats(s, False) if row[0] == name)
    _, docs = addresses(ts)
    queries = load(x / "queries" / file)["reads"]
    walks = load(x / "walks" / file)["reads"]
    with np.load(b / "trial/order" / (name + ".npz")) as f:
        assert f["ids"].tolist() == list(docs)
        ranks = f["dynamic"]
    cases = []
    for row, q, w, times in zip(
        load(y / "trial/reads" / file), queries, walks, ranks, strict=True
    ):
        add = row["added"]
        union = (
            {k for k, v in zip(docs, times, strict=True) if v}
            | set(add["activity"])
            | set(add["near"])
        )
        assert union == docs.keys()
        cases.append({"question": q["text"], "rank": q["base"], "guided": w["guided"]})
    assert len(cases) == 20
    rows = [[k, d["role"], d["time_anchor"], d["content"]] for k, d in docs.items()]
    write(out / "input.json", {"id": name, "rows": rows, "cases": cases})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
