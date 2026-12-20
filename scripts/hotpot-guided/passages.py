"""Exploratory evidence selection with a fixed, previously frozen graph path."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from prepare import fold, has, lines, records
from verify import cues


def choose(q, meta, r):
    assert q["id"] == meta["ID"] == r["ID"]
    answers = {"opening": [], "terms": [], "mention": []}
    if not r["Both"]:
        return answers
    i, j = r["Both"][:2]
    pages = q["context"]["sentences"]
    titles = q["context"]["title"]
    want = cues(q["question"]) - cues(titles[i]) - cues(titles[j])
    left = [want & cues(s) for s in pages[i]]
    right = [want & cues(s) for s in pages[j]]

    def pair(pool):
        def score(ab):
            a, b = ab
            return len(left[a] | right[b]), len(left[a]) + len(right[b]), -a, -b

        a, b = max(((a, b) for a in pool for b in range(len(right))), key=score)
        return [[i, a], [j, b]]

    answers["opening"] = [[i, 0], [j, 0]]
    answers["terms"] = pair(range(len(left)))
    witness = meta["Witness"][f"{i}/{j}"]
    if witness:
        answers["mention"] = pair(witness)
    return answers


def assess(q, pair, size):
    pages = q["context"]["sentences"]
    titles = q["context"]["title"]
    sf = q["supporting_facts"]
    required = set(zip(sf["title"], sf["sent_id"], strict=True))
    spans = list(pair)
    if size == 4:
        for p, a in pair:
            if len(pages[p]) > 1:
                spans.append([p, a - 1 if a else 1])
    assert len(spans) <= size and len({tuple(x) for x in spans}) == len(spans)
    complete = required <= {(titles[p], a) for p, a in spans}
    return int(complete), int(
        complete and any(has(fold(q["answer"]), fold(pages[p][a])) for p, a in spans)
    )


def main():
    pred = Path("passages.jsonl")
    with pred.open("w") as f:
        for q, m, r in zip(
            records(), lines("hot.jsonl"), lines("ranks.pred"), strict=True
        ):
            print(
                json.dumps([q["id"], choose(q, json.loads(m), json.loads(r))]), file=f
            )
    digest = hashlib.sha256(pred.read_bytes()).hexdigest()
    indices = np.random.default_rng(20261220).integers(0, 400, size=(10000, 400))
    cases = list(zip(records(True), lines(pred), strict=True))
    assert len(cases) == 400
    result = []
    for size in (2, 4):
        for name in ("opening", "terms", "mention"):
            scores = []
            for q, line in cases:
                key, choices = json.loads(line)
                assert key == q["id"]
                scores.append(assess(q, choices[name], size))
            matches, span = np.array(scores).T
            if name == "opening":
                before = matches
            delta = matches - before
            lo, hi = np.quantile(delta[indices].mean(axis=1) * 100, [0.025, 0.975])
            result.append(
                {
                    "budget": size,
                    "method": name,
                    "all": len(matches),
                    "support": matches.sum(),
                    "with_answer": span.sum(),
                    "wins": int((delta > 0).sum()),
                    "losses": int((delta < 0).sum()),
                    "delta_pp": round(delta.mean() * 100, 3),
                    "low": round(lo, 3),
                    "high": round(hi, 3),
                    "sha256": digest,
                }
            )
    with Path("passages.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(result[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)


if __name__ == "__main__":
    main()
