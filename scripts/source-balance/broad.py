"""Route from question text alone and widen the exchange graph before reading labels."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recurrence import Index, inspect
from span_read import inputs
from window_pack import matrix

SYNTHESIS = re.compile(
    r"\b(?:summari[sz]\w*|summar(?:y|ies)|overview|comprehensive|recap|synthesi\w*|roundup|rundown|consolidat\w*|in aggregate|overall|all (?:the |of the )?(?:advice|suggestions|steps|recommendations|points|topics)|across (?:our|the|multiple|different))\b",
    re.IGNORECASE,
)


def unique(*groups):
    return list(dict.fromkeys(x for group in groups for x in group))


def run(s, notes, prior, topic, out):
    verify(notes, topic, "rank-seal.csv", "topic-return")
    verify(notes, topic, "seal.csv", "topic-return")
    directory = out / "wide"
    directory.mkdir()
    (out / "probe").symlink_to(prior / "base/graph/probe")
    seals = []
    totals = Counter(routed=0, no_link=0, no_path=0)
    with graph(out) as execute:
        for scope, docs, questions, sims in inputs(s, notes):
            f = scope + ".json"
            past = load(topic / "rank" / f)
            chosen = {}
            keys = list(docs)
            active = [
                i for i, r in enumerate(questions) if SYNTHESIS.search(r["question"])
            ]
            totals.update(questions=len(past), routed=len(active))
            if active:
                index = Index([(u, r) for _, _, u, r in docs.values()])
                with np.load(matrix(s, scope)) as data:
                    vectors = data["a"]
                for j in active:
                    row = past[j]
                    q = questions[j]["question"]
                    _, order, want, _ = index.search(q, sims[j], 100)
                    candidates = [keys[k] for k in order]
                    assert candidates[: len(row["expanded"])] == row["expanded"]
                    links = index.previous(order, want)
                    flat, path, live = inspect(
                        execute,
                        docs,
                        keys,
                        vectors,
                        q,
                        vectors[len(keys) + j],
                        order,
                        links,
                    )
                    first = unique(row["joint"], row["flat"], row["expanded"])
                    guided = unique(path, flat, candidates)
                    other = unique(flat, candidates)
                    assert len(set(candidates)) == len(guided) == len(other)
                    totals.update(
                        candidates=len(guided),
                        prior=len(first),
                        links=len(live),
                        no_link=int(not live),
                        no_path=int(not path),
                        guided=int(bool(path)),
                        changed=int(guided != other),
                        tail=int(len(flat) < len(guided)),
                    )
                    chosen[f"{scope}-{j + 1}"] = {
                        "old": first,
                        "flat": other,
                        "guided": guided,
                        "hybrid": candidates,
                        "links": live,
                    }
            dst = directory / f
            dst.write_text(json.dumps(chosen, separators=(",", ":")))
            seals.append({"file": "wide/" + f, "sha256": sha(dst)})
            print(scope, len(active), flush=True)
    assert len(seals) == 100 and totals["questions"] == 2000
    save(out / "routes.csv", [totals])
    save(out / "routes-seal.csv", seals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
