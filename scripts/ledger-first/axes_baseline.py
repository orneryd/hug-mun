"""Replay previous prompts and extend the comparison to new synthetic cases."""

import json
import sys
from contextlib import closing
from pathlib import Path

from axes_ingest import proposals
from axes_trial import run_gate
from epoch_ingest import classify, client
from epoch_overlap import normalize
from reader import digest, load


def main(base, prior, lab):
    rows = load(lab / "axes.json")
    types = load(lab / "typed.json")
    requests = []
    roles = []
    with closing(client("reader")) as c:
        for old, source, (group, r, _) in zip(
            rows, types[: len(rows)], proposals(base), strict=True
        ):
            assert digest(r["data"]) == old["input"]
            result = classify(c, lab / "joint-cache", r["data"])
            assert (
                prior / "duration-cache" / (result["key"] + ".json")
            ).exists() != group.startswith("fresh")
            roles.append(result)
            # The old model used one label. Only S and H were admissible.
            # Retain original raw source flags even for schedule projections.
            span = {k: r[k] for k in source["span"] if k != "role"}
            span["role"] = result["role"]
            joint = source | {
                "span": span,
                "schedule": False,
                "status": "A",
                "identity": "S",
            }
            norm = span.copy()
            if (
                norm["same"]
                and norm["clean"]
                and norm["ended"]
                and norm["immediate"]
                and norm["role"] == "S"
            ):
                # pair() already compared the explicit subject strings.
                normalize(norm)
            timing = "H" if span["ended"] and span["immediate"] else "S"
            requests.extend(
                [
                    joint,
                    joint | {"span": norm},
                    joint | {"span": span | {"role": timing}},
                ]
            )
    (lab / "joint.json").write_text(json.dumps(roles))
    run_gate(lab / "baseline", requests)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
