"""Reconstruct search and packing from frozen hits, then unlock reference groups."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
import sys

from pools import pools

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ordering"))
from score import paired, read, score, write
from select_timeline import candidates, fit

STUDY = HERE.parents[1] / "notes/ai-generated/scoped"
ARMS = ("global", "sections")


def select(record, original, index):
    raw, matched = pools(record["raw"], original["lengths"], index)
    order = record["order"]
    assert len(order) == len(set(order)) and set(order) == set(matched[0]) | set(matched[1])
    assert len(record["ns"]) == 11 and min(record["ns"]) >= 0
    times = record["ns"][0], sum(record["ns"][1:])
    stats = dict(historical_match=int(set(raw[0]) == set(original["ranked"])),
                 cached=record["cached"], fresh=len(order)-record["cached"],
                 matched=len(matched[0]), shared=len(set(matched[0]) & set(matched[1])))
    plans = []
    for j, arm in enumerate(ARMS):
        keep = set(matched[j])
        ranked = [k for k in order if k in keep]
        stats[arm+"_ns"] = times[j]
        stats[arm+"_unique"] = len(raw[j])
        scopes = record["raw"][1:] if j else record["raw"][:1]
        for k, name in enumerate(("hybrid", "keyword", "vector")):
            stats[arm+"_"+name] = sum(len(scope[k]) for scope in scopes)
        pack = candidates(original["costs"], original["lengths"], ranked)
        plans.append(dict(union=raw[j], matched=ranked, ranked_only=fit(ranked, original["costs"], 20000),
                          early_ranked=pack["early_ranked"], early_rounds=pack["early_rounds"]))
    return stats, plans


def trial(split):
    features = read(split, "inputs")
    raw = json.loads((STUDY / (split+".json")).read_text())
    plans = [select(r, f, i) for i, (r, f) in enumerate(zip(raw, features, strict=True))]
    assert len(plans) == 70
    costs, rows = [], []
    refs = read(split, "references")
    for q, ((stats, arms), f, ref) in enumerate(zip(plans, features, refs, strict=True), 1):
        costs.append(dict(split=split, q=q, **stats))
        modes = ["all"] if split == "500K" else ["lower", "upper"]
        if split == "1M" and not ref["ambiguous"]:
            modes.append("unique")
        for mode in modes:
            for stage in arms[0]:
                row = dict(split=split, q=q, thread=ref["thread"], mode=mode, stage=stage,
                           groups=len(ref["groups"]))
                for arm, stages in zip(ARMS, arms):
                    ids = stages[stage]
                    chars = sum(f["costs"][k] for k in ids)
                    if stage not in ("union", "matched"):
                        assert ids == sorted(set(ids)) and chars <= 20000
                    hits, complete, every = score(ref["groups"], set(ids), strict=mode != "upper")
                    for metric, value in zip(("n", "chars", "hits", "complete", "every"),
                                             (len(ids), chars, hits, complete, every)):
                        row[arm+"_"+metric] = value
                rows.append(row)
    return costs, rows


def summarize(key, rows):
    split, mode, stage = key
    pairs = [dict(thread=r["thread"], complete=r["sections_complete"], baseline=r["global_complete"])
             for r in rows]
    result = dict(split=split, mode=mode, stage=stage, n=len(rows), groups=sum(r["groups"] for r in rows))
    for arm in ARMS:
        for metric in ("hits", "complete", "every", "n"):
            field = arm+"_"+metric
            result[field] = sum(r[field] for r in rows)
    result["wins"] = sum(r["complete"] > r["baseline"] for r in pairs)
    result["losses"] = sum(r["complete"] < r["baseline"] for r in pairs)
    estimate = paired(pairs) if mode in ("all", "unique") else [""]*6
    result.update(delta_pp=estimate[0], lo_pp=estimate[1], hi_pp=estimate[2],
                  sign_p=estimate[5] if stage == "matched" else "")
    return result


def main(dest, splits):
    rows, costs, timing = [], [], []
    for split in splits:
        stats, data = trial(split)
        rows.extend(data)
        costs.extend(stats)
        for j, arm in enumerate(ARMS):
            ns = [r[arm+"_ns"] for r in stats]
            timing.append(dict(split=split, arm=arm, queries=len(ns), calls=len(ns)*(30 if j else 3),
                               requested=len(ns)*120,
                               returned=sum(r[arm+"_"+k] for r in stats for k in ("hybrid","keyword","vector")),
                               distinct=sum(r[arm+"_unique"] for r in stats),
                               matched=sum(r["matched"] for r in stats),
                               median_ms=round(median(ns)/1e6, 3), total_ms=round(sum(ns)/1e6, 3)))
    groups = defaultdict(list)
    for row in rows:
        groups[row["split"], row["mode"], row["stage"]].append(row)
    dest.mkdir(parents=True, exist_ok=True)
    write(dest, "summary.csv", [summarize(k, group) for k, group in groups.items()])
    write(dest, "by-question.csv", rows)
    write(dest, "costs.csv", costs)
    write(dest, "timing.csv", timing)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main(Path(sys.argv[1]), sys.argv[2:] or ["500K", "1M"])
