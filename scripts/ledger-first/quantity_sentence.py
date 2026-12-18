"""Post hoc control check. Vary only the context around a marked expression."""

import json
import sys
from contextlib import closing
from pathlib import Path

from quantity_controls import REPORTS
from quantity_ingest import PROMPT, classify
from quantity_rules import BOUNDARY
from reader import load
from temporal_classify import client


def sentence(r):
    text = REPORTS[int(r["scope"][4:]) - 1]
    a = r["offset"]
    b = a + len(r["literal"])
    start = BOUNDARY.split(text[:a])[-1][-190:]
    end = BOUNDARY.split(text[b:])[0][:150]
    return {"report": start + "[[" + text[a:b] + "]]" + end}


def main(lab):
    results = []
    with closing(client("reader")) as c:
        for i, r in enumerate(load(lab / "frozen.json")):
            if not r["fixture"]:
                continue
            decision = classify(
                c, lab / "quantity-cache", sentence(r), prompt=PROMPT, alphabet="DLRGBU"
            )
            results.append({"i": i, **decision})
            print(i, r["role"], decision["role"], flush=True)
    (lab / "sentence.json").write_text(json.dumps(results))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
