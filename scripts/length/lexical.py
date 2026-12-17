"""Diagnostic only. Build overlap sets independently of the scoring references."""
import json
from pathlib import Path
import sys

from compare import STUDY, load_prior, read, score, write


def freeze(original, event, dest):
    parts = json.loads((original/"sections.json").read_text())
    data = json.loads((event/"request.json").read_text())
    docs = {v["id"]: set(v["text"].split()) for v in data["items"]}
    result = []
    for query in data["queries"]:
        terms = set(query["kw"].split())
        ids = sum(parts[query["scope"]], [])
        result.append([i for i, k in enumerate(ids) if not terms.isdisjoint(docs[k])])
    with dest.open("x") as out:
        out.write(json.dumps(result, separators=(",", ":"))+"\n")


def audit(split):
    overlaps = json.loads((STUDY/(split+"-overlap.json")).read_text())
    records = json.loads((STUDY/(split+".json")).read_text())
    inputs = read(split, "inputs")
    refs = read(split, "references")
    data = zip(load_prior(split), records, overlaps, inputs, refs, strict=True)
    for i, ((hybrid, vector, old), r, ids, f, ref) in enumerate(data, 1):
        if ref["ambiguous"]:
            continue
        assert ids == sorted(set(ids)) and all(0 <= p < len(f["costs"]) for p in ids)
        groups = ref["groups"]
        shared = set(ids)
        fixed = set(hybrid) | set(vector)
        actual = fixed.union(*old, *r["controls"])
        fixed_or_shared = fixed | shared
        actual_hits = score(groups, actual)[0]
        missed = [g for g in groups if not score([g], actual)[1]]
        possible = score(groups, fixed_or_shared)
        yield dict(split=split, q=i, groups=len(groups), any_shared=score(groups, shared)[0],
                   actual_hits=actual_hits, missed=len(missed), missed_with_overlap=score(missed, shared)[0],
                   missed_without_overlap=len(missed)-score(missed, shared)[0],
                   fixed_or_shared=possible[0], possible_complete=possible[1],
                   actual_outside_proxy=sum(not score([g], fixed_or_shared)[1] and score([g],actual)[1]
                                     for g in groups))


if __name__ == "__main__":
    if sys.argv[1] == "freeze":
        freeze(*map(Path, sys.argv[2:]))
    else:
        write(Path(sys.argv[1]), "overlap.csv", [r for split in ("500K", "1M") for r in audit(split)])
