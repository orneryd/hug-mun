"""Seal source inventories before replay. Never open question labels."""

import hashlib
import json
import sys
from pathlib import Path

from dialogue_pack import chats
from examples import NOTES
from reports import table


def run(s, out):
    dest = out / "receipts"
    dest.mkdir()

    def write(name, sequence):
        rows = [
            [k, i, hashlib.sha256(text.encode()).hexdigest()] for k, i, text in sequence
        ]
        (dest / (name + ".json")).write_text(json.dumps(rows))

    for scope, turns, _ in chats(s, False):
        write(
            scope,
            ((t["role"][0] + str(i), i, t["content"]) for i, t in enumerate(turns, 1)),
        )
    reports = table(NOTES / "reports.csv")
    write(
        "fiction",
        sorted(
            ((k, int(r["received"]), r["text"]) for k, r in reports.items()),
            key=lambda row: (row[1], row[0]),
        ),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
