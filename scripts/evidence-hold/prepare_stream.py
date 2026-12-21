"""Offline, one isolated conversation at a time. No reference columns."""

import json
import re
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
from prepare import documents, files, unpack

# A reversible hint, never a guarantee of ownership, identity, or validity.
PAIR = re.compile(
    r"\b(my|our|the) +([a-z][\w-]*(?: +[a-z][\w-]*){0,4}) +(?:is|are|was|were) +(?:now +)?"
    r"([$£€]?\d[\d,]*(?:\.\d+)?(?:%| +(?:ms|milliseconds?|seconds?|minutes?|hours?|days?|weeks?|months?|years?|dollars?|gb|mb)\b)?)"
    r"(?![\w/:-])",
    re.IGNORECASE,
)


def fields(text):
    pairs = {}
    for m in PAIR.finditer(text):
        slot = " ".join((m[1] + " " + m[2]).lower().split())
        pairs.setdefault(slot, set()).add(m[3].lower().rstrip(","))
    return [{"key": k, "value": next(iter(v))} for k, v in pairs.items() if len(v) == 1]


def generate(s, out):
    src = s / "beam-full-2026-12-17/sources"
    for level, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            r = batch.to_pylist()[0]
            scope = f"{level}-{int(r['conversation_id']):02}"
            reports = [
                {"id": k, "text": text, "fields": fields(text)}
                for k, (_, _, text, _) in documents(list(unpack(r["chat"]))).items()
            ]
            folder = s / "beam-m3-2026-12-17/data" / scope
            qs = json.loads((folder / "blind.json").read_text())
            ranks = json.loads((folder / "rankings.json").read_text())
            questions = [
                {"text": q["question"], "base": x["porter-hybrid-24"]}
                for q, x in zip(qs, ranks, strict=True)
            ]
            assert len(questions) == 20
            dst = out / (scope + ".json")
            dst.with_suffix(".part").write_text(
                json.dumps({"scope": scope, "reports": reports, "questions": questions})
            )
            dst.with_suffix(".part").rename(dst)
            print(
                scope, len(reports), sum(len(x["fields"]) for x in reports), flush=True
            )


if __name__ == "__main__":
    generate(*map(Path, sys.argv[1:]))
