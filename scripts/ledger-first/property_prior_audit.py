"""Independent offline comparison. Never import or run vendor code."""

import ast
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
from measure import files, save, sha
from reader import load


def moment(r):
    return datetime.fromisoformat(r["asOf"])


def audit(past, beam, out):
    src = beam / "sources"
    summary = []
    kinds = []
    shards = {}
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        shards.setdefault(split, []).append(path)
    for split, paths in shards.items():
        folder = past / "beam" / "results" / split.lower()
        meta = load(folder / "summary.json")
        saved = folder / "results.jsonl"
        with saved.open() as stream:
            rows = [json.loads(line) for line in stream]
        lookup = {r["questionId"]: r for r in rows}
        assert len(rows) == len(lookup) == meta["questions"]
        order = []
        updates = []
        verbatim = 0
        for path in paths:
            for batch in pq.ParquetFile(path).iter_batches(
                batch_size=1, columns=["conversation_id", "probing_questions"]
            ):
                doc = batch.to_pylist()[0]
                cid = int(doc["conversation_id"])
                qs = ast.literal_eval(doc["probing_questions"])
                for category, questions in qs.items():
                    for i, q in enumerate(questions):
                        r = lookup.pop(f"{cid}_{category}_{i}")
                        assert (
                            r["question"] == q["question"] and category == r["category"]
                        )
                        if category == "event_ordering":
                            ref = q["ordering_tested"]
                            assert ref and ref == r["judge"]["reference"]
                            verbatim += int(
                                all(
                                    t.casefold() in q["question"].casefold()
                                    for t in ref
                                )
                            )
                            ordinal = all(
                                re.match(rf"^\s*{n}(?:st|nd|rd|th)\b", t, re.IGNORECASE)
                                for n, t in enumerate(ref, 1)
                            )
                            order.append((r, ordinal, len(set(ref)) >= 2))
                        if category == "knowledge_update":
                            updates.append(r)
        assert not lookup and len(order) == len(updates)
        assert math.isclose(
            mean(r["score"] for r, _, _ in order),
            meta["categories"]["event_ordering"]["mean"],
            abs_tol=1e-12,
        )
        ends = {r["conversationId"]: moment(r) for r, _, _ in order}
        earlier = sum(moment(r) < ends[r["conversationId"]] for r in updates)
        assert all(moment(r) == ends[r["conversationId"]] for r, _, _ in order)
        summary.append(
            {
                "split": split,
                "matched_questions": len(rows),
                "ordering": len(order),
                "same_reference": len(order),
                "explicit_ordinals": sum(o for _, o, _ in order),
                "nonconstant_identity_ranks": sum(x for _, _, x in order),
                "all_entries_verbatim_in_question": verbatim,
                "near_one": sum(
                    math.isclose(r["score"], 1, abs_tol=1e-12, rel_tol=0)
                    for r, _, _ in order
                ),
                "updates": len(updates),
                "earlier_than_end": earlier,
                "results_sha": sha(saved),
                "revision": meta["datasetRevision"],
            }
        )
        for cat, group in (
            ("ordering", [r for r, _, _ in order]),
            ("updates", updates),
        ):
            c = Counter()
            top = Counter()
            for r in group:
                hits = r["recall"]["results"]
                c.update({x["artifact"]["kind"] for x in hits})
                if hits:
                    top[hits[0]["artifact"]["kind"]] += 1
            kinds.extend(
                {
                    "split": split,
                    "task": cat,
                    "questions": len(group),
                    "kind": k,
                    "present": c[k],
                    "first": top[k],
                    "mean_reported_tokens": round(
                        mean(r["recall"]["usedEvidenceTokens"] for r in group), 1
                    ),
                }
                for k in sorted(c)
            )
    assert sum(r["matched_questions"] for r in summary) == 2000
    save(out / "prior-audit.csv", summary)
    save(out / "prior-artifacts.csv", kinds)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
