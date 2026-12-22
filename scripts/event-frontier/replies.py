"""Prepare source-local reply text independently of questions and reference data."""

import json
import sys
from pathlib import Path

from dialogue_pack import chats
from inventory import addresses


def prepare(s, out):
    out.mkdir()
    count = chars = words = 0
    for scope, ts, _ in chats(s, False):
        _, docs = addresses(ts)
        turns = [
            {"id": k, "text": v["content"]}
            for k, v in docs.items()
            if v["role"] == "assistant"
        ]
        frozen = json.loads(
            (s / "action-rows-v1/parsed" / (scope + ".json")).read_text()
        )
        assert set(frozen) == {k for k, v in docs.items() if v["role"] == "user"}
        count += len(turns)
        chars += sum(len(r["text"]) for r in turns)
        words += sum(len(r["text"].split()) for r in turns)
        (out / (scope + ".json")).write_text(json.dumps({"reports": turns}))
    print(count, chars, words)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
