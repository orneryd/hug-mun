"""Score independent per-field expectations, including evidence addresses."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from scope_binding import extract, read


def expected(name, obj):
    actor = {"mara": ["p"]} if name not in ("neither", "item") else {}
    item = (
        {obj: ["i"]}
        if name in ("item", "both", "person_conflict", "item_conflict", "partial")
        else {}
    )
    if name == "person_conflict":
        actor["jo"] = ["p2"]
    if name == "item_conflict":
        item["table"] = ["i2"]

    def state(vals):
        return {
            "state": "unknown"
            if name == "partial" or not vals
            else "conflict"
            if len(vals) > 1
            else "supported",
            "evidence": vals,
        }

    return {"actor": state(actor), "obj": state(item)}


def run(root):
    units = json.loads((root / "units.json").read_text())
    frames = json.loads((root / "spacy.json").read_text())
    mentions = [extract(t, row[0]) for t, row in zip(units, frames, strict=True)]
    assert all(
        not m.refs
        for text in ("Mara arrived.", "... by the garage.")
        for m in mentions[units.index(text)]
    )
    totals = defaultdict(Counter)
    rows = []
    for j, c in enumerate(json.loads((root / "cases.json").read_text())):
        target = expected(c["name"], ["bike", "crate", "fence", "letter"][j // 9])
        for mode in ("none", "latest", "unscoped", "scoped"):
            got = read(c, mentions, mode)
            rev = read({**c, "rows": c["rows"][::-1]}, mentions, mode)
            assert got == rev
            totals[mode].update(
                n=1,
                exact=int(got == target),
                fields=sum(got.get(k) == v for k, v in target.items()),
                unsupported=sum(
                    v["state"] == "supported" and v != target[k] for k, v in got.items()
                ),
                missed=sum(
                    v["state"] == "supported"
                    and got.get(k, {}).get("state") != "supported"
                    for k, v in target.items()
                ),
                conflicts=sum(
                    v["state"] == "conflict" and got.get(k) == v
                    for k, v in target.items()
                ),
            )
            rows.append({"case": j, "mode": mode, "got": got, "expected": target})
    save(root / "panel.csv", [dict(arm=k, **v) for k, v in totals.items()])
    (root / "checks.json").write_text(json.dumps(rows, sort_keys=True))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
