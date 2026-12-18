"""Counterbalance letters and definition order without changing the scored run."""

import json
import re
import sys
from contextlib import closing
from pathlib import Path

from axes_ingest import PREFIX, PROMPTS, proposals
from epoch_ingest import classify, client
from reader import digest, load

SWAP = {"H": "U", "U": "H", "S": "E", "E": "S", "G": "G"}


def prompts():
    letters, original = PROMPTS["timing"]
    intro, *choices = re.split(r" (?=[HSGEU] = )", original)
    assert "".join(c[0] for c in choices) == letters
    reverse = " ".join([intro, *reversed(choices)])
    recode = re.sub(r"\b[HSGEU]\b", lambda m: SWAP[m[0]], original)
    return letters, {"reverse": reverse, "recode": recode}


def main(base, lab):
    rows = load(lab / "axes.json")
    sample = sorted(
        (i for i, r in enumerate(rows) if r["group"].startswith("beam")),
        key=lambda i: digest([rows[i]["row"]["scope"], rows[i]["row"]["turn"]]),
    )[:20]
    alphabet, variants = prompts()
    output = []
    with closing(client("reader")) as c:
        for i, (_, r, _) in enumerate(proposals(base)):
            if i not in sample and rows[i]["group"].startswith("beam"):
                continue
            data = r["data"]
            assert digest(data) == rows[i]["input"]
            row = {"index": i}
            for name, prompt in variants.items():
                record = classify(
                    c,
                    lab / "axis-cache",
                    data,
                    prompt=PREFIX + prompt,
                    alphabet=alphabet,
                )
                code = record["role"]
                row[name] = code if name == "reverse" else SWAP[code]
                row[name + "Hash"] = record["key"]
            output.append(row)
            print(len(output), i, flush=True)
    assert len(output) == 46
    (lab / "sensitivity.json").write_text(json.dumps(output))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
