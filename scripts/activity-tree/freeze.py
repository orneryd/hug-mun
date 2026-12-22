"""Convert the private source-only maps to scoped activity keys and UTF-8 offsets."""
import datetime
import hashlib
import json
import sys
from pathlib import Path

study = Path(__file__).resolve().parents[2] / "notes/ai-generated"
roles = "instruction preference plan deadline availability occurrence correction progress hypothetical request other".split()


def freeze(data, src, out, histories=("08", "13", "fiction"), include_legacy=True):
    manifest = json.loads((study / "story-keys/manifest.json").read_text())
    exports = {}
    for who in "AB":
        for n in histories:
            name = n if n == "fiction" else "100K-" + n
            raw = (data / (name + ".jsonl")).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == manifest[name]
            rows = [json.loads(line) for line in raw.splitlines()]
            assert [[p["key"], p["text"]] for p in rows] == json.loads((src / (n+".json")).read_text())
            panel = who + n + ".tsv"
            inputs = (src / panel).read_text().splitlines()
            exports[panel] = ["key\ttopic\tintent\tday\tstart\tend"]
            for line, p in zip(inputs, (r for r in rows if r["speaker"] != "assistant"), strict=True):
                key, parent, activity, intent, day, anchor = line.split("\t")
                assert p["key"] == key and parent and activity and "/" not in parent+activity
                assert intent in roles and anchor and p["text"].count(anchor) == 1, line
                if day != "-":
                    assert datetime.date.fromisoformat("2000-" + day).isoformat()[5:] == day
                start = p["text"].encode().index(anchor.encode())
                exports[panel].append("\t".join((key, parent+"/"+activity, intent, day, str(start),
                                                str(start+len(anchor.encode())))))
    if include_legacy:
        legacy = (src/"legacy.tsv").read_text().splitlines()
        expected = {(map_id, row.split("\t")[1]) for map_id in ("A01","A02","B01","B02")
                    for row in (study/"dual-paths"/(map_id+".tsv")).read_text().splitlines()[1:]}
        for row in legacy:
            panel, activity, parent = row.split("\t")
            assert parent
            expected.remove((panel,activity))
        assert not expected
        exports["legacy.tsv"] = legacy
    for file, rows in exports.items():
        with (out/file).open("x") as f:
            print(*rows, sep="\n", file=f)


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
