"""Post hoc audit of abstentions. Never used to select an anchor."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import NOTES, csv_rows
from implicit_anchor import CUE, describe, keywords
from measure import save, sha
from reader import load


def diagnose(root, out):
    metadata = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    by_scope = defaultdict(list)
    for r in csv_rows(out / "trace.csv"):
        if r["decision"] == "unsupported":
            by_scope[r["key"]].append(int(r["index"]))
    results = []
    for scope, indices in sorted(by_scope.items()):
        file = root / "inputs" / (scope + ".json")
        assert sha(file) == metadata[scope]["input_sha"]
        questions = load(root / "questions" / (scope + ".json"))
        turns = [text for _, text in load(file)]
        terms = [keywords(text) for text in turns]
        for i in indices:
            words = keywords(CUE.search(questions[i])[2])
            assert words
            reports = [
                describe(turns[j]) for j, seen in enumerate(terms) if words <= seen
            ]
            assert not any(r.safe for r in reports)
            results.append(
                {
                    "key": scope,
                    "index": i,
                    "terms": len(words),
                    "matching_turns": len(reports),
                    "single_day": sum(r.day is not None for r in reports),
                }
            )
    save(out / "unsupported.csv", results)


if __name__ == "__main__":
    diagnose(*map(Path, sys.argv[1:]))
