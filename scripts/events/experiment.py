"""Compare a full-message keyword channel with one built from extractive cues."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "notes/ai-generated/events"
sys.path.insert(0, str(HERE.parent / "scoped"))
from analyze import candidates, fit, paired, read, score, write
from pools import interleave
from overlap import overlap

ARMS = ("full", "event")


def pools(common, record, size):
    """Preserve channel and rank order. A duplicate consumes only its first slot."""
    hybrid, _, vector = common["raw"][0]
    left, right = record["keyword"]
    for channel in (hybrid, vector, left, right):
        if len(channel) > 40 or len(set(channel)) != len(channel) or any(
                type(k) is not int or not 0 <= k < size for k in channel):
            raise ValueError("invalid channel")
    unions = [interleave([hybrid, k, vector]) for k in (left, right)]
    cap = min(map(len, unions))
    return unions, [u[:cap] for u in unions]


def select(common, record, features):
    costs = features["costs"]
    unions, matched = pools(common, record, len(costs))
    order = record["order"]
    assert len(set(order)) == len(order) and set(order) == set(matched[0]) | set(matched[1])
    arms = {}
    for arm, union, ids in zip(ARMS, unions, matched, strict=True):
        enabled = set(ids)
        ranked = [i for i in order if i in enabled]
        packed = candidates(costs, features["lengths"], ranked)
        arms[arm] = {"union": union, "matched": ranked, "ranked_only": fit(ranked, costs, 20000),
                     "early_ranked": packed["early_ranked"], "early_rounds": packed["early_rounds"]}
    return arms


def previous(split):
    return json.loads((STUDY.parent / "scoped" / (split+".json")).read_text())


def trial(split):
    data = json.loads((STUDY / (split+".json")).read_text())
    features = read(split, "inputs")
    previous_hits = previous(split)
    plans = [select(c, r, f) for c, r, f in zip(previous_hits, data, features, strict=True)]
    assert len(plans) == 70
    rows, costs = [], []
    for q, (arms, f, ref, r, c) in enumerate(zip(plans, features, read(split, "references"),
                                                  data, previous_hits, strict=True), 1):
        left, right = r["keyword"]
        costs.append(dict(split=split, q=q, matched=len(arms["full"]["matched"]),
                          full_hits=len(left), event_hits=len(right), common=len(set(left)&set(right)),
                          original_set=int(set(left) == set(c["raw"][0][1])),
                          original_order=int(left == c["raw"][0][1]),
                          full_ns=r["ns"][0], event_ns=r["ns"][1],
                          cached=r["cached"], fresh=len(r["order"])-r["cached"]))
        modes = ["all"] if split == "500K" else ["lower", "upper"]
        if split == "1M" and not ref["ambiguous"]:
            modes.append("unique")
        for mode in modes:
            for stage in arms["full"]:
                row = dict(split=split, mode=mode, stage=stage, q=q, thread=ref["thread"],
                           groups=len(ref["groups"]))
                for name in ARMS:
                    selected = arms[name][stage]
                    chars = sum(f["costs"][i] for i in selected)
                    if stage not in ("union", "matched"):
                        assert selected == sorted(set(selected)) and chars <= 20000
                    hits, complete, every = score(ref["groups"], set(selected), mode != "upper")
                    for tag, value in (("n",len(selected)), ("chars",chars), ("hits",hits),
                                       ("complete",complete), ("every",every)):
                        row[name+"_"+tag] = value
                if mode in ("all", "unique"):
                    groups = [{p for options in g for p in options} for g in ref["groups"]]
                    common = overlap(set(arms["full"][stage]), set(arms["event"][stage]), groups)
                    row.update(both=common["both"], neither=common["neither"],
                               full_only=common["global_only"], event_only=common["sections_only"])
                else:
                    row.update(both="", neither="", full_only="", event_only="")
                rows.append(row)
    return rows, costs


def summarize(key, rows):
    split, mode, stage = key
    pairs = [dict(thread=r["thread"], baseline=r["full_complete"], complete=r["event_complete"])
             for r in rows]
    valid = mode in ("all", "unique")
    estimate = paired(pairs) if valid else [""]*6
    result = dict(split=split, mode=mode, stage=stage, n=len(rows))
    for item in ("groups", "full_n", "event_n", "full_hits", "event_hits", "full_complete",
                 "event_complete", "full_every", "event_every", "both", "neither", "full_only", "event_only"):
        result[item] = sum(r[item] for r in rows) if rows[0][item] != "" else ""
    result.update(wins=sum(r["complete"] > r["baseline"] for r in pairs),
                  losses=sum(r["complete"] < r["baseline"] for r in pairs),
                  delta_pp=estimate[0], lo_pp=estimate[1], hi_pp=estimate[2],
                  sign_p=estimate[-1] if stage == "matched" else "")
    return result


def main(dest, splits):
    rows, costs, timings = [], [], []
    for split in splits:
        results, detail = trial(split)
        rows.extend(results)
        costs.extend(detail)
        for arm in ARMS:
            ns = [r[arm+"_ns"] for r in detail]
            timings.append(dict(split=split, arm=arm, calls=len(ns), median_ms=round(median(ns)/1e6, 3),
                                total_ms=round(sum(ns)/1e6, 3), returned=sum(r[arm+"_hits"] for r in detail),
                                matched=sum(r["matched"] for r in detail)))
    groups = defaultdict(list)
    for row in rows:
        groups[row["split"], row["mode"], row["stage"]].append(row)
    dest.mkdir(parents=True, exist_ok=True)
    write(dest, "summary.csv", [summarize(k, v) for k, v in groups.items()])
    write(dest, "by-question.csv", rows)
    write(dest, "costs.csv", costs)
    write(dest, "timing.csv", timings)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]), sys.argv[2:] or ["500K", "1M"])
