"""Freeze the digest review sample without ever reading model decisions."""

import json
import sys
from pathlib import Path

from clauses import NOTES, csv_rows
from promotion import stream
from reader import digest, load
from resolve_infer import crop
from semantic_infer import candidates


def sample(work, root, prior):
    original = (work / "previous" / "previous" / "previous").resolve()
    raw = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    items = {}
    for file in sorted((original / "inputs").glob("*.json")):
        scope = file.stem
        data = load(file)
        quotes = {
            f"e{m['turn']}.{e['offset']}": e["quote"]
            for m in data["messages"]
            for e in m["events"]
        }
        for obs, attr, menu, text in candidates(
            stream(data, root, prior, raw.pop(scope)), quotes
        ):
            h = digest([scope, obs["source"]])
            earlier = {
                k: [crop(quotes[x["source"]]) for x in group]
                for k, group in menu.items()
            }
            items[h] = [attr["field"], attr["value"], attr["unit"], text, earlier]
    assert len(items) == 1053 and not raw
    (work / "unlabeled.json").write_text(
        json.dumps({h: items[h] for h in sorted(items)[:32]})
    )


if __name__ == "__main__":
    sample(*map(Path, sys.argv[1:]))
