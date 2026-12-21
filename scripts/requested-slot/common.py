"""Compare warning changes on common support after sealing both readers."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from measure import save

from read_slot import state


def run(s, base, focus):
    totals = defaultdict(Counter)
    for k, _, meta in chats(s, True):
        file = k + ".json"
        old, new = [
            json.loads((root / "requests" / file).read_text()) for root in (base, focus)
        ]
        prev = json.loads((s / "distinct-evidence-v1/replay/orders" / file).read_text())
        labels = [cat for cat, qs in ast.literal_eval(meta).items() for _ in qs]
        for a, b, p, cat in zip(old, new, prev, labels, strict=True):
            x, y = [state(t, "local", 96)[0] for t in (a, b)]
            parsed = (
                ("both" if x != "unparsed" else "focus")
                if y != "unparsed"
                else ("base" if x != "unparsed" else "neither")
            )
            group = "abstention" if cat == "abstention" else "other"
            totals[group, parsed].update(
                n=1,
                word=int(p["flags"]["mention"]["missing"]),
                base=int(x.startswith("no_")),
                focus=int(y.startswith("no_")),
                add=int(x == "candidate" and y.startswith("no_")),
                drop=int(y == "candidate" and x.startswith("no_")),
            )
    save(
        focus / "common.csv",
        [dict(group=g, parsed=p, **v) for (g, p), v in totals.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
