"""Add attributed reply candidates without reading reference questions or answers."""

import json
import sys
from pathlib import Path

from dialogue_pack import chats
from reply_search import adjacent


def write_inputs(s, out):
    directory = out / "exchanges"
    directory.mkdir()
    for scope, turns, labels in chats(s):
        assert labels is None
        rows = [
            {"user": f"u{i}", "reply": f"a{j}", "text": turns[j - 1]["content"]}
            for i, j in sorted(adjacent(turns, len(turns)))
        ]
        (directory / (scope + ".json")).write_text(json.dumps(rows))


if __name__ == "__main__":
    write_inputs(*map(Path, sys.argv[1:]))
