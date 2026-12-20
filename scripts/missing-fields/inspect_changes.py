"""Private review only. Reads matching excerpts from previously sealed packets."""

import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from prewrite import encode
from reader import load
from role_match_score import records

from fields import study
from score_fields import digits, target, values


def inspect(s, notes, out):
    verify(notes, out, "seal.csv", study(out))
    changed = {
        r["name"]
        for r in csv_rows(out / "stages.csv")
        if int(r["gained"]) + int(r["lost"])
    }
    for name, _, width, _, refs, bank, _, _, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or name not in changed:
            continue
        scope, n = name.rsplit("-", 1)
        q = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")[int(n) - 1][
            "question"
        ]
        expected = target(ref, q, values(bank, refs))
        page = load(out / "pack" / (scope + ".json"))[name]
        seen = {}
        snippets = {}
        for m in ("linked", "Pair"):
            _, view = encode(bank, page[m])
            seen[m] = values(view, refs & view.keys()) & expected
            snippets[m] = [r[2] for k in sorted(refs & view.keys()) for r in view[k]]
        for direction, change, arm in [
            ("+", seen["Pair"] - seen["linked"], "Pair"),
            ("-", seen["linked"] - seen["Pair"], "linked"),
        ]:
            if not change:
                continue
            print(name, direction, sorted(change), q[:145])
            for lines in (ref, snippets[arm]):
                print(
                    " / ".join(t[:215] for t in lines if digits(t) & change)[:460],
                    flush=True,
                )


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
