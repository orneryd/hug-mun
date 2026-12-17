"""Post hoc overlap of retrieved evidence under the two strategies."""
from collections import Counter
import json
from pathlib import Path
import sys
from analyze import STUDY, read, select, write


def overlap(a, b, groups):
    counts = Counter((bool(g & a), bool(g & b)) for g in groups)
    return dict(both=counts[True, True], global_only=counts[True, False],
                sections_only=counts[False, True], neither=counts[False, False],
                uncapped_complete=int(counts[False, False] == 0))


def audit(split):
    inputs = read(split, "inputs")
    raw = json.loads((STUDY / (split+".json")).read_text())
    plans = [select(r, f, i)[1] for i, (r, f) in enumerate(zip(raw, inputs, strict=True))]
    refs = read(split, "references")
    for stage in ("matched", "early_rounds"):
        stats = Counter()
        for (whole, local), ref in zip(plans, refs, strict=True):
            if ref["ambiguous"]:
                continue
            groups = [{p for alternatives in g for p in alternatives} for g in ref["groups"]]
            stats.update(overlap(set(whole[stage]), set(local[stage]), groups))
            stats["n"] += 1
        yield dict(split=split, stage=stage, **stats)


if __name__ == "__main__":
    write(Path(sys.argv[1]), "overlap.csv",
          [r for split in (sys.argv[2:] or ["500K", "1M"]) for r in audit(split)])
