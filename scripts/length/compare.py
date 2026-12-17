"""Build equal candidate lists from frozen rankings, then score against BEAM."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from controls import CONTROLS

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "notes/ai-generated/length"
sys.path.insert(0, str(HERE.parent/"events"))
from experiment import candidates, fit, interleave, paired, previous, read, score, write

ARMS = ("full", "event", *CONTROLS)


def load_prior(split):
    earlier = json.loads((STUDY.parent/"events"/(split+".json")).read_text())
    return [(row["raw"][0][0], row["raw"][0][2], e["keyword"])
            for row, e in zip(previous(split), earlier, strict=True)]


def channels(common, controls, n):
    hybrid, vector, old = common
    keyword = [*old, *controls]
    if len(keyword) != len(ARMS):
        raise ValueError("missing keyword arm")
    for ranking in [hybrid, vector, *keyword]:
        if (len(ranking) > 40 or len(set(ranking)) != len(ranking)
                or any(type(i) is not int or not 0 <= i < n for i in ranking)):
            raise ValueError("invalid ranking")
    unions = [interleave([hybrid, kw, vector]) for kw in keyword]
    k = min(map(len, unions))
    return keyword, unions, [u[:k] for u in unions]


def choose(common, record, features):
    costs = features["costs"]
    keyword, unions, matched = channels(common, record["controls"], len(costs))
    order = record["order"]
    if len(order) != len(set(order)) or set(order) != set().union(*matched):
        raise ValueError("incomplete or duplicate reranking")
    plans = {}
    for arm, kw, full, pool in zip(ARMS, keyword, unions, matched, strict=True):
        keep = set(pool)
        ranked = [i for i in order if i in keep]
        opening = candidates(costs, features["lengths"], ranked)["early_rounds"]
        plans[arm] = dict(keyword=kw, union=full, matched=ranked,
                          ranked_only=fit(ranked, costs, 20000), openings=opening)
    return plans


def evaluate(split):
    frozen = json.loads((STUDY/(split+".json")).read_text())
    features = read(split, "inputs")
    common = load_prior(split)
    plans = [choose(c, r, f) for c, r, f in zip(common, frozen, features, strict=True)]
    assert len(plans) == 70
    refs = read(split, "references")
    rows, reach = [], []
    for q, (c, plan, ref, f) in enumerate(zip(common, plans, refs, features, strict=True), 1):
        groups = ref["groups"]
        modes = ["all"] if split == "500K" else ["lower", "upper"]
        if split == "1M" and not ref["ambiguous"]:
            modes.append("unique")
        if not ref["ambiguous"]:
            fixed = set(c[0]) | set(c[1])
            any_hit = fixed.union(*(p["keyword"] for p in plan.values()))
            core = score(groups, fixed)
            combined = score(groups, any_hit)
            reach.append(dict(split=split, q=q, groups=len(groups), fixed_hits=core[0],
                              fixed_complete=core[1], combined_hits=combined[0],
                              combined_complete=combined[1], missing=len(groups)-combined[0]))
        for mode in modes:
            for stage in plan["event"]:
                for arm in ARMS:
                    ids = plan[arm][stage]
                    chars = sum(f["costs"][i] for i in ids)
                    if stage in ("ranked_only", "openings"):
                        assert ids == sorted(set(ids)) and chars <= 20000
                    hit, complete, every = score(groups, set(ids), mode != "upper")
                    rows.append(dict(split=split, mode=mode, stage=stage, q=q, thread=ref["thread"],
                                     arm=arm, n=len(ids), chars=chars, groups=len(groups),
                                     hits=hit, complete=complete, every=every))
    return rows, reach


def main(dest, splits):
    detail, diagnostics = [], []
    for split in splits:
        rows, reach = evaluate(split)
        detail.extend(rows)
        diagnostics.extend(reach)
    groups = defaultdict(lambda: defaultdict(list))
    for r in detail:
        groups[r["split"], r["mode"], r["stage"]][r["arm"]].append(r)
    summary = []
    for (split, mode, stage), arms in groups.items():
        for name, rows in arms.items():
            result = dict(split=split, mode=mode, stage=stage, arm=name, questions=len(rows))
            for k in ("n", "groups", "hits", "complete", "every"):
                result[k] = sum(r[k] for r in rows)
            pairs = []
            for event, control in zip(arms["event"], rows, strict=True):
                assert event["q"] == control["q"]
                pairs.append(dict(thread=event["thread"], complete=event["complete"],
                                  baseline=control["complete"]))
            result["event_wins"] = sum(p["complete"] > p["baseline"] for p in pairs)
            result["event_losses"] = sum(p["complete"] < p["baseline"] for p in pairs)
            primary = (stage == "matched" and mode in ("all", "unique")
                       and name in ("prefix", "random1"))
            estimate = paired(pairs) if primary else [""]*6
            result.update(event_delta_pp=estimate[0], lo_pp=estimate[1], hi_pp=estimate[2],
                          sign_p=estimate[5])
            summary.append(result)
    dest.mkdir(exist_ok=True, parents=True)
    write(dest, "summary.csv", summary)
    write(dest, "by-question.csv", detail)
    write(dest, "reach.csv", diagnostics)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]), sys.argv[2:] or ["500K", "1M"])
