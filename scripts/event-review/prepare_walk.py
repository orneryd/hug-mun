"""Create isolated retrieval inputs with no references, route keys or answer labels."""

import json
import sys
from pathlib import Path

from cursor import LIMITS
from dialogue_pack import chats
from examples import NOTES
from incident_follow import propose
from pack_source import dump
from reports import table

from read_review import snapshot


def prepare(s, native, prior, out):
    dest = out / "queries"
    dest.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        _, docs, parents, _, groups, _ = snapshot(s, scope, ts)
        if not groups:
            continue
        data = json.loads((native / "input" / name).read_text())
        assert all(docs[r["id"]]["content"] == r["text"] for r in data["reports"])
        raw = json.loads((prior / "results" / name).read_text())
        reads = {}
        for i, (q, packet) in enumerate(zip(data["questions"], raw, strict=True)):
            for cap in LIMITS:
                visible = [parents.get(k, k) for k, _, _ in packet[str(cap)]["notice"]]
                starts = list(dict.fromkeys(k for k in visible if k in groups))[:4]
                if starts:
                    reads[f"{i}/{cap}"] = {"text": q["text"], "base": starts}
        if reads:
            (dest / name).write_text(dump({"reports": data["reports"], "reads": reads}))
    raw = table(NOTES / "reports.csv")
    for r in propose(native):
        src, stage = r["source"], r["stage"]
        order = sorted(raw, key=lambda k: (int(raw[k]["received"]), k))
        reports = [
            {"id": k, "text": raw[k]["text"]}
            for k in order
            if stage != "arrival"
            or int(raw[k]["received"]) <= int(raw[src]["received"])
        ]
        reads = {"seed": {"text": raw[src]["text"], "base": [src]}}
        (dest / f"fiction-{stage}-{src}.json").write_text(
            dump({"reports": reports, "reads": reads})
        )


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
