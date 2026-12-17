"""Post hoc audit, run only after selection. References never affect the selector."""
from collections import Counter
from pathlib import Path
import sys
from score import candidates, paired, read, score, trial, write


def diagnostics(split, mode):
    features = read(split, "inputs")
    plans = [candidates(**f) for f in features]
    rows = [r for r in trial(split) if r["mode"] == mode and r["method"] == "early_rounds"]
    diffs = paired(rows)
    audit = Counter()
    for i, (f, ref, plan) in enumerate(zip(features, read(split, "references"), plans, strict=True)):
        if mode == "unique" and ref["ambiguous"]:
            continue
        groups = ref["groups"]
        pool = set(f["ranked"])
        audit["pool_hits"] += score(groups, pool)[0]
        audit["pool_complete"] += score(groups, pool)[1]
        available = [set(p[0] for p in g if len(p) == 1) for g in groups]
        if all(available):
            chosen = {min(g, key=lambda k: (f["costs"][k], k)) for g in available}
            size = sum(f["costs"][p] for p in chosen)
            audit["fit"] += int(size <= 20000)
            audit["largest_witness"] = max(audit["largest_witness"], size)
        for name in ("early_ranked", "early_rounds"):
            hits = set(plan[name])
            audit[name + "_outside_pool"] += sum(
                not g.intersection(pool) and bool(g.intersection(hits)) for g in available)
        audit["missing_ids"] += sum(not o for g in groups for o in g)
    return dict(split=split, mode=mode, n=len(rows), pool_hits=audit["pool_hits"],
                pool_complete=audit["pool_complete"], witness_fits=audit["fit"],
                largest_witness_chars=audit["largest_witness"], missing_ids=audit["missing_ids"],
                baseline_groups_outside_pool=audit["early_ranked_outside_pool"],
                early_rounds_groups_outside_pool=audit["early_rounds_outside_pool"],
                early_rounds_delta_pp=diffs[0], lo_pp=diffs[1], hi_pp=diffs[2])


if __name__ == "__main__":
    out = Path(sys.argv[1])
    write(out, "diagnostic.csv", [diagnostics("500K", "all"), diagnostics("1M", "unique")])
