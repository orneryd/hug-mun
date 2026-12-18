"""Post hoc sensitivity to the scope of the request exclusion."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from leads_luna import dispatch, identity, write
from measure import save
from reader import load
from semantic_ingest import PROMPT, vote

REVISED = PROMPT.replace("requests, denials", "denials").replace(
    "Reply with",
    "A can be a request. In B reject a mere request but allow an independent factual assertion alongside a request. Reply with",
)


def run(lab, notes, live):
    original = load(lab / "full/jobs.json") | load(lab / "qualifiers.json")
    sources = []
    for x in csv_rows(lab / "full/direct.csv"):
        sources.append(("turn", x["case"], "", "", x["key"]))
    for x in csv_rows(lab / "full/links.csv"):
        if x["demo"] == "1" or x["vote"] == "S":
            sources.append(("clause", x["scope"], x["p"], x["r"], x["key"]))
    for x in csv_rows(notes / "qualifiers.csv"):
        if x["full_key"]:
            sources.append(("turn", x["scope"], x["p"], x["r"], x["full_key"]))
    jobs = {}
    rows = []
    for view, name, p, r, k in sources:
        task = original[k]
        assert task["instructions"] == PROMPT and set(json.loads(task["input"])) == {
            "A",
            "B",
        }
        new = task | {"instructions": REVISED}
        h = identity(new)
        jobs[h] = new
        rows.append(
            {"view": view, "scope": name, "p": p, "r": r, "original": k, "revised": h}
        )
    write(lab / "probe.json", jobs)
    old = dispatch(lab, original, False)
    answers = dispatch(lab, jobs, live)
    for x in rows:
        x["before"] = vote(old[x["original"]])
        x["after"] = vote(answers[x["revised"]])
    save(notes / "probe.csv", rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] == ["--live"])
