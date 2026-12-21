"""Send authorized sources and already visible starts to isolated native graphs."""

import json
import sys
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from examples import NOTES
from read_review import snapshot
from reports import table
from review_reports import relay_pairs


def prepare(s, base, control, out):
    dest = out / "queries"
    dest.mkdir(parents=True)
    root = s / "evidence-stop-v1/native"
    for scope, ts, _ in chats(s, False):
        r, docs, parents, *_ = snapshot(s, scope, ts)
        raw = json.loads((root / "input" / (scope + ".json")).read_text())
        rows = raw["reports"]
        assert [t["id"] for t in rows] == r.keys
        assert all(t["text"] == docs[t["id"]]["content"] for t in rows)
        pairs = [[u, a] for u, a in zip(r.keys, r.replies, strict=True) if a]
        replies = [{"id": a, "text": docs[a]["content"]} for _, a in pairs]
        assert len(parents) == len(pairs) == len(docs) - len(rows)
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            order = z["mention"]
        with np.load(control / "depth" / (scope + ".npz")) as z:
            ids = z["ids"].tolist()
            delivered = z["128000neutral"] == 0
        reads = []
        for q, seq, marks in zip(raw["questions"], order, delivered, strict=True):
            initial = {ids[i] for i in np.flatnonzero(marks)}
            starts = [r.keys[j] for j in seq if r.keys[j] in initial][:24]
            reads.append({"text": q["text"], "base": starts})
        data = {"reports": rows, "replies": replies, "pairs": pairs, "reads": reads}
        (dest / (scope + ".json")).write_text(json.dumps(data, ensure_ascii=False))
    raw = table(NOTES / "reports.csv")
    for path in sorted((base / "native/queries").glob("fiction-*.json")):
        data = json.loads(path.read_text())
        stage, src = path.stem.split("-")[1:]
        reports = data["reports"]
        visible = {r["id"] for r in reports}
        assert src in visible
        pairs = relay_pairs(root, raw, stage, src, visible)
        assert all({a, b} <= visible for a, b in pairs)
        data.update(reads=[data["reads"]["seed"]], pairs=pairs, fiction=True)
        (dest / path.name).write_text(json.dumps(data))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
