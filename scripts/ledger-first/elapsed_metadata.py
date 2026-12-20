"""Post-prediction audit. Never expose metadata to the graph or reader."""

import re
import sys
from datetime import date, datetime
from pathlib import Path

import pyarrow.parquet as pq
from elapsed_trial import STUDY_ID
from field_retain import mentions
from identity_slots_dates import verify
from measure import files, save, unpack


def parse_anchor(value):
    try:
        return datetime.strptime(value, "%B-%d-%Y").date()
    except ValueError:
        return None


def readable(value):
    if parse_anchor(value):
        return True
    if list(mentions(value)):
        return True
    try:
        date.fromisoformat(value.split("T")[0].split(" ")[0])
    except ValueError:
        return False
    return True


def audit(s, notes, lab):
    verify(notes, lab, "seal.csv", STUDY_ID)
    src = s / "beam-full-2026-12-17/sources"
    out = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            row = batch.to_pylist()[0]
            scope = f"{split}-{int(row['conversation_id']):02}"
            turns = [x for x in unpack(row["chat"]) if x["role"] == "user"]
            anchors = [str(x.get("time_anchor") or "").strip() for x in turns]
            values = set(anchors) - {""}
            known = {t for t in values if readable(t)}
            same = partial = hyphenated = 0
            for t, x in zip(anchors, turns, strict=True):
                content = x["content"]
                hyphenated += bool(re.search(r"\b[A-Z][a-z]+-\d{1,2}-\d{4}\b", content))
                day = parse_anchor(t)
                if not day:
                    continue
                dates = [(y, m, d) for _, _, m, d, y in mentions(content)]
                same += (day.year, day.month, day.day) in dates
                partial += (0, day.month, day.day) in dates
            out.append(
                {
                    "hyphenated_text": hyphenated,
                    "equivalent": same,
                    "month_day": partial,
                    "scope": scope,
                    "turns": len(turns),
                    "field": sum("time_anchor" in x for x in turns),
                    "nonempty": sum(bool(t) for t in anchors),
                    "distinct": len(values),
                    "readable": sum(t in known for t in anchors),
                    "literal": sum(
                        bool(t and t.casefold() in x["content"].casefold())
                        for t, x in zip(anchors, turns, strict=True)
                    ),
                }
            )
    assert (
        len({r["scope"] for r in out}) == len(out) == 100
        and sum(x["turns"] for x in out) == 163559
    )
    save(lab / "metadata.csv", out)
    print({k: sum(x[k] for x in out) for k in out[0] if k != "scope"})


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
