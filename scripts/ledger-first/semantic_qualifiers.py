"""Separate positive-only diagnostic. Never modifies the frozen reader inputs."""

import re
import sys
from pathlib import Path

from clauses import csv_rows
from leads_luna import dispatch, identity, write
from measure import save
from semantic_ingest import cases, request, vote


def examine(lab, notes, live):
    rows = list(csv_rows(lab / "full/links.csv"))
    tasks = {}
    trace = []
    for scope, raw, claims, demo in cases(lab / "source", notes / "fixtures.csv"):
        if demo:
            continue
        for x in rows:
            if x["scope"] != scope or x["vote"] != "S":
                continue
            a, b = [claims[int(x[k])] for k in ("p", "r")]
            texts = [
                re.sub(r"\s*->->\s*[\d,]+\s*$", "", raw[c["turn"]]) for c in (a, b)
            ]
            size = sum(map(len, texts))
            key = ""
            if size <= 16000:
                payload = request(*texts)
                key = identity(payload)
                tasks[key] = payload
            trace.append(
                {k: x[k] for k in ("scope", "p", "r", "key")}
                | {"chars": size, "full_key": key}
            )
    write(lab / "qualifiers.json", tasks)
    outputs = dispatch(lab, tasks, live)
    for x in trace:
        x["full_vote"] = vote(outputs[x["full_key"]]) if x["full_key"] else "skipped"
    save(notes / "qualifiers.csv", trace)


if __name__ == "__main__":
    examine(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] == ["--live"])
