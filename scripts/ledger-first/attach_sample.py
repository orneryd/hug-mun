"""Blinded prompt sample for the supplemental multi-date pointer audit."""

import sys
from pathlib import Path

from attach_infer import identity, inventory, task
from attach_select import decode
from clauses import csv_rows
from measure import save
from reader import digest


def sample(f, prior, part, pn, n):
    best = {}
    for s, t, stamp, words, text, expected in inventory(f, prior, part, pn, n):
        if expected or s == "100K-01" or "OTHER" not in words:
            continue
        key = digest([s, t, stamp[0]])
        if (s, t) not in best or best[s, t][0] > key:
            best[s, t] = (key, identity(task(words)), words)
    return sorted(best.values())[:20]


def grade(items, n, lab, out):
    codes = {r["request"]: r["code"] for r in csv_rows(lab / "attachments.csv")}
    rows = []
    for (key, h, words), r in zip(items, csv_rows(n / "spot-key.csv"), strict=True):
        assert key == r["key"]
        code = codes[h]
        status, _, verb, _ = decode(words, code)
        want = r["actions"].split()
        action = code.split("|")[2] if verb else ""
        rows.append(
            {
                "key": key,
                "request": h,
                "status": status,
                "status_ok": int(status == r["status"]),
                "action": action,
                "action_ok": int(action in want) if want else "",
            }
        )
    save(out / "spot.csv", rows)


if __name__ == "__main__":
    f, prior, part, pn, n, lab, out = map(Path, sys.argv[2:])
    items = sample(f, prior, part, pn, n)
    if sys.argv[1] == "inspect":
        for i, (k, h, words) in enumerate(items):
            print(i, k[:8], " ".join(f"{j}{w}" for j, w in enumerate(words, 1)))
    elif sys.argv[1] == "grade":
        grade(items, n, lab, out)
