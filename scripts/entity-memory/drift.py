"""Compare reports under default indexing and a content-only allowlist."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import sources
from measure import save
from reply_score import tables


def inspect(s, old, out):
    pre = tables(old, "results.jsonl")
    rows = {
        r["scope"]: r
        for r in map(json.loads, (out / "prior.jsonl").read_text().splitlines())
    }
    counts = defaultdict(Counter)
    assert len(rows) == 100
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        tasks = [q for qs in ast.literal_eval(labels).values() for q in qs]
        data = rows.pop(scope)
        overlay = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        original = pre.pop(scope)
        pairs = [
            ("default", original, data["post"]),
            ("restrict", original, data["contentStart"]),
            ("scoped", data["contentStart"], data["contentEnd"]),
        ]
        for title, baseline, aug in pairs:
            for q, alt, a, b in zip(
                tasks,
                [q for qs in overlay.values() for q in qs],
                baseline,
                aug,
                strict=True,
            ):
                ref = q.get("source_chat_ids")
                assert (
                    ref == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                _, want = sources(ref, index)
                for method in ("guided", "wide"):
                    x, y = a[method], b[method]
                    oldhit = bool(want and want.issubset(x))
                    newhit = bool(want and want.issubset(y))
                    c = counts[title, method]
                    c.update(
                        questions=1,
                        eligible=int(bool(want)),
                        changed=int(x != y),
                        changed_sets=int(set(x) != set(y)),
                        before=len(x),
                        after=len(y),
                        complete_before=int(oldhit),
                        complete_after=int(newhit),
                        gain=int(newhit and not oldhit),
                        loss=int(oldhit and not newhit),
                    )
    assert not pre and not rows
    save(
        out / "drift.csv",
        [
            {"comparison": title, "path": method, **c}
            for (title, method), c in sorted(counts.items())
        ],
    )


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
