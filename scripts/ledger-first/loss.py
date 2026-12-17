"""Number preservation diagnostics, never used to generate or rank results."""

import ast
import sys
from pathlib import Path

import pyarrow.parquet as pq
from measure import files, ids, numeric, save, sha, targets, unpack
from reader import load, pack
from run_store import render


def audit(root, base, dest):
    src = base / "sources"
    report = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            turns = list(unpack(row["chat"]))
            labels = [
                (cat, q)
                for cat, g in ast.literal_eval(row["probing_questions"]).items()
                for q in g
            ]
            old = load(root / "runs" / key / "result.json")
            source = root / "repeat" / key / "result.json"
            windows = load(source)
            for i, ((cat, q), arm, w) in enumerate(
                zip(labels, old, windows, strict=True)
            ):
                hits = arm["96"]
                assert [a[:2] for a in hits] == [b[:2] for b in w]
                if cat != "knowledge_update":
                    continue
                reason, _, overlap = targets(q, turns, [])
                if reason != "valid" or overlap:
                    continue
                names = ids(q["source_chat_ids"]["updated_info"])
                selected = {
                    j: t["content"]
                    for j, t in enumerate(turns, 1)
                    if t["role"] == "user" and str(t["id"]) in names
                }
                assert len(selected) == len(names)
                needed = (numeric(q["answer"]) - numeric(q["question"])) & numeric(
                    "\n".join(selected.values())
                )
                payload = render(w)
                short = w[: len(payload.split("\n"))] if payload else []
                full = hits[: pack(hits).count("\n")]

                def present(rows, selected=selected, needed=needed):
                    values = numeric(
                        "\n".join(" ".join(r[2:]) for r in rows if r[0] in selected)
                    )
                    return int(needed <= values) if needed else ""

                report.append(
                    {
                        "key": key,
                        "index": i,
                        "required": len(needed),
                        "fields": present(full),
                        "windows": present(short),
                        "turns": present(
                            [
                                [r[0], 0, selected[r[0]]]
                                for r in hits
                                if r[0] in selected
                            ]
                        ),
                        "trim": len(w) - len(short),
                        "chars": len(payload),
                        "reads_sha": sha(source),
                    }
                )
    assert len(report) == 180
    save(dest / "numbers.csv", report)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
