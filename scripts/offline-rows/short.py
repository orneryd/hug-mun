"""Compress only the sealed choice prompts. Keep all alternatives and scores."""

import json
import sys
from pathlib import Path

from activity_fields import fields
from question_audit import proposals
from reader import digest


def run(s, notes, old, out):
    text = fields(s, notes)
    queries = {
        n: digest(words)
        for n, _, words, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    jobs = []
    for r in json.loads((old / "panel.json").read_text()):
        if not r["ids"]:
            continue
        k = r["key"]
        opts = r["options"]
        if k.startswith("r"):
            req = r["request"]
        else:
            req = " ".join(text["question", queries[k[:-1]], k[-1]]).strip()
            opts = [
                " ".join(text["source", digest(w.split(" ")), "a"][:2]).strip() or "?"
                for w in opts
            ]
        p = (
            req
            + "? "
            + " ".join(k + " " + v for k, v in zip("ABCDE", opts))
            + " Answer:"
        )
        jobs.append({"key": k, "prompt": p, "scores": r["scores"]})
    assert len(jobs) == 363
    (out / "jobs.json").write_text(json.dumps(jobs))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
