"""Bind independent marks to original message bytes, preserving uncertainty."""
import datetime
import hashlib
import json
import sys
from pathlib import Path

study = Path(__file__).resolve().parents[2] / "notes/ai-generated"
manifest = json.loads((study / "story-keys/manifest.json").read_text())
roles = set("request intent scheduled due availability reported correction hypothetical uncertain other".split())


def freeze(inputs, maps, dest):
    for suffix in ("05", "14"):
        scope = "100K-" + suffix
        data = (inputs / (scope + ".jsonl")).read_bytes()
        assert hashlib.sha256(data).hexdigest() == manifest[scope]
        passages = [json.loads(line) for line in data.splitlines()]
        assert json.loads((maps / (suffix + ".json")).read_text()) == [
            [p["key"], p["text"]] for p in passages]
        for who in "AB":
            name = who + suffix
            raw = (maps / (name + ".tsv")).read_text().splitlines()
            result = ["key\ttopic\tevent\trole\tdate\tstart\tend"]
            for line, p, reply in zip(raw, passages[::2], passages[1::2], strict=True):
                key, topic, event, role, date, span = line.split("\t")
                assert key == p["key"] and p["speaker"] == "user" and reply["speaker"] == "assistant"
                assert role in roles and topic and event and span and p["text"].count(span) == 1, line
                if date != "-":
                    assert datetime.date.fromisoformat(date).isoformat() == date
                start = p["text"].encode().index(span.encode())
                result.append("\t".join([key, topic, event, role, date, str(start),
                                         str(start + len(span.encode()))]))
            target = dest / (name + ".tsv")
            with target.open("x") as out:
                out.write("\n".join(result) + "\n")
            print(name, len(raw), hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
