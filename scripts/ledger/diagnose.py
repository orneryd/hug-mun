"""After scoring only. Could ANY eight topics cover the cited groups?"""

import json
import sys
from functools import cache
from pathlib import Path

from evaluate_ledger import STUDY, prev


def possible(groups, budget):
    @cache
    def visit(remaining, left):
        if not remaining:
            return True
        if not left:
            return False
        pivot = min(remaining, key=len)
        return any(visit(frozenset(g for g in remaining if t not in g), left - 1) for t in pivot)

    return visit(frozenset(map(frozenset, groups)), budget)


def diagnose(dest):
    rows = []
    for s in prev.SPLITS:
        graphs = json.loads((STUDY / (s + ".json")).read_text())
        for i, ref in enumerate(prev.read(s, "references")):
            if ref["ambiguous"]:
                continue
            g = graphs[i // 2]
            assert g["scope"] == ref["thread"]
            assert all(len(src) == 1 for group in ref["groups"] for src in group)
            groups = [{g["messages"][src[0]][0] for src in group} for group in ref["groups"]]
            topics = {k for k, *_ in g["queries"][i % 2]["rrf"]}
            rows.append(
                {
                    "split": s,
                    "q": i + 1,
                    "possible": int(possible(groups, 8)),
                    "actual": int(all(group & topics for group in groups)),
                }
            )
    prev.write(dest, "oracle.csv", rows)


if __name__ == "__main__":
    diagnose(Path(sys.argv[1]))
