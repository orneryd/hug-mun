"""Replace private span text with validated UTF-8 offsets before committing maps."""
import datetime
import hashlib
import json
import sys
from pathlib import Path

roles = "instruction preference plan deadline availability occurrence correction progress hypothetical request other".split()
study = Path(__file__).resolve().parents[2] / "notes/ai-generated"


def freeze(data, source, dest):
    manifest = json.loads((study / "story-keys/manifest.json").read_text())
    for panel in ("A01", "B01", "A02", "B02", "R05"):
        name = "100K-" + panel[1:]
        raw = (data / (name + ".jsonl")).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == manifest[name]
        passages = [json.loads(line) for line in raw.splitlines()]
        inputs = (source / (panel + ".tsv")).read_text().splitlines()
        output = ["key\ttopic\tintent\tday\tstart\tend"]
        for line, p, r in zip(inputs, passages[::2], passages[1::2], strict=True):
            key, topic, intent, day, span = line.split("\t")
            assert p["key"] == key and p["speaker"] == "user" and r["speaker"] == "assistant"
            assert topic and intent in roles and span and p["text"].count(span) == 1, line
            if day != "-":
                assert datetime.date.fromisoformat("2000-" + day).isoformat()[5:] == day
            start = p["text"].encode().index(span.encode())
            output.append("\t".join((key, topic, intent, day, str(start), str(start + len(span.encode())))))
        with (dest / (panel + ".tsv")).open("x") as f:
            print(*output, sep="\n", file=f)


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
