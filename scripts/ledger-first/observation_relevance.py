"""Post hoc scoring-only audit of overlap with cited turns. Never used for ranking."""

import ast
import re
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from clauses import csv_rows
from clock_dates import dates
from epoch_ingest import PERIOD
from measure import files, group_sources, save, unpack
from reader import load

HINT = re.compile(r"^Candidate T(\d+) \([^\n]*?\) / T(\d+) \(", re.MULTILINE)


def audit(base, lab):
    source = base / "sources"
    panels = load(lab / "observed/packets.json")
    info = {r["name"]: r for r in csv_rows(lab / "decisions.csv")}
    status = {
        r["name"]: r["status"]
        for r in csv_rows(lab / "coverage.csv")
        if r["arm"] == "observed"
    }
    out = []
    for split, path in files(source / "100K/data.parquet", source, source / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            scope = f"{split}-{int(doc['conversation_id']):02}"
            turns = list(unpack(doc["chat"]))
            for j, q in enumerate(
                ast.literal_eval(doc["probing_questions"])["temporal_reasoning"], 1
            ):
                key = f"{scope}-{j}"
                if status[key] != "valid":
                    continue
                groups = group_sources(q, turns)
                cited = {int(x[1:]) for group in groups for opts in group for x in opts}
                text = panels[key]["evidence"]
                assert panels[key]["question"] == q["question"]
                hints = [{int(i), int(k)} for i, k in HINT.findall(text)]
                roles = info[key]["roles"]
                assert len(hints) == len(roles)
                sources = [turns[i - 1]["content"] for i in cited]
                days = [{v for _, _, v in dates(s) if v} for s in sources]
                target = [h for h, r in zip(hints, roles, strict=True) if r in "EOM"]
                out.append(
                    {
                        "name": key,
                        "cited_turns": len(cited),
                        "any_duration": int(any(PERIOD.search(s) for s in sources)),
                        "two_full_dates": int(len(set().union(*days)) >= 2),
                        "shown": len(hints),
                        "touch": sum(bool(h & cited) for h in hints),
                        "target": len(target),
                        "target_touch": sum(bool(h & cited) for h in target),
                        "target_fully_cited": sum(h <= cited for h in target),
                    }
                )
    assert len(out) == 195
    save(lab / "relevance.csv", out)
    for k in list(out[0])[1:]:
        print(k, sum(r[k] for r in out), Counter(bool(r[k]) for r in out))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
