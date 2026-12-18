"""Single-sentence timing ablation. No modification of scored outputs."""

import json
import sys
from contextlib import closing
from pathlib import Path

from axes_ingest import PREFIX, PROMPTS, proposals
from axes_trial import run_gate
from epoch_ingest import classify, client
from reader import digest, load


def main(base, lab):
    sample = {r["index"] for r in load(lab / "sensitivity.json")}
    sources = load(lab / "axes.json")
    typed = load(lab / "typed.json")
    alphabet, original = PROMPTS["timing"]
    prompt = original.replace(" Prefer H over S for that case.", "")
    assert prompt != original
    rows = []
    requests = []
    with closing(client("reader")) as c:
        for i, (_, r, _) in enumerate(proposals(base)):
            if i not in sample:
                continue
            assert digest(r["data"]) == sources[i]["input"]
            v = classify(
                c,
                lab / "axis-cache",
                r["data"],
                prompt=PREFIX + prompt,
                alphabet=alphabet,
            )
            rows.append(v | {"index": i})
            old = typed[i]
            requests.append(old | {"span": old["span"] | {"role": v["role"]}})
            print(len(rows), i, flush=True)
    assert len(rows) == 46
    (lab / "priority.json").write_text(json.dumps(rows))
    run_gate(lab / "priority", requests)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
