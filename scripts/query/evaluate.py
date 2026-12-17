"""Score the keyword experiment and trace the previously missed groups separately."""
import base64
from collections import defaultdict
import json
from pathlib import Path
import sys
from freeze_query import ARMS, pool_lists, previous
from experiment import candidates, fit, paired, read, score, write

STUDY = Path(__file__).resolve().parents[2]/"notes/ai-generated/query"
STAGES = ("keyword", "union", "matched", "ranked_only", "openings")


def prepare_choices(common, record, feature):
    costs = feature["costs"]
    unions, lists = pool_lists(common, record["keyword"], len(costs))
    order = record["order"]
    if set(order) != set().union(*lists) or len(set(order)) != len(order):
        raise ValueError("wrong candidate order")
    selected = {}
    for name, kw, union, chosen in zip(ARMS, record["keyword"], unions, lists, strict=True):
        keep = set(chosen)
        ranked = [p for p in order if p in keep]
        texts = candidates(costs, feature["lengths"], ranked)
        selected[name] = dict(keyword=kw, union=union, matched=ranked,
                              ranked_only=fit(ranked, costs, 20000), openings=texts["early_rounds"])
    return selected


def trace(groups, earlier, flags, selections):
    missed = [g for g in groups if not score([g], earlier)[1]]
    zero, shared = [], []
    for g in missed:
        bucket = shared if any(flags[p] & 1 for opts in g for p in opts) else zero
        bucket.append(g)
    for label, part in [("no_overlap", zero), ("shared", shared)]:
        def restored(bits):
            return sum(any(flags[p] & bits for opts in g for p in opts) for g in part)
        for arm, stages in selections.items():
            yield dict(bucket=label, arm=arm, groups=len(part), short=restored(2), stop=restored(4),
                       short_stop=restored(8), any_restored=restored(14), feedback=restored(16),
                       **{s: score(part, set(stages[s]))[0] for s in STAGES})


def trial(split):
    def frozen(study):
        return json.loads((STUDY.parent/study/(split+".json")).read_text())
    common, raw, features = previous(split), frozen("query"), read(split, "inputs")
    choices = [prepare_choices(c, r, f) for c, r, f in zip(common, raw, features, strict=True)]
    assert len(choices) == 70
    previous_events, controls = frozen("events"), frozen("length")
    refs = read(split, "references")
    detail, recovery, checks = [], [], []
    for i, (r, plan, f, ref, prior) in enumerate(zip(raw, choices, features, refs, common, strict=True)):
        groups = ref["groups"]
        flags = base64.b64decode(r["flags"], validate=True)
        assert len(flags) == len(f["costs"])
        checks.append(dict(split=split, q=i+1, requested=r["requested"], groups=len(groups),
                           repeated_ids=int(ref["ambiguous"]), repeat_matches=sum(r["same"]),
                           prior_match=int(r["keyword"][0] == prior["raw"][0][1]),
                           cached=r["cached"], fresh=len(r["order"])-r["cached"],
                           **dict(zip(ARMS, r["lengths"], strict=True))))
        if not ref["ambiguous"]:
            earlier = set().union(*prior["raw"][0], *previous_events[i]["keyword"],
                                  *controls[i]["controls"])
            for row in trace(groups, earlier, flags, plan):
                recovery.append(dict(split=split, q=i+1, **row))
        modes = ["all"] if split == "500K" else ["lower", "upper"]
        if split == "1M" and not ref["ambiguous"]:
            modes.append("unique")
        for mode in modes:
            for stage in STAGES:
                for arm in ARMS:
                    ids = plan[arm][stage]
                    chars = sum(f["costs"][k] for k in ids)
                    if stage in ("openings", "ranked_only"):
                        assert chars <= 20000 and ids == sorted(set(ids))
                    hit, complete, every = score(groups, set(ids), mode != "upper")
                    detail.append(dict(split=split, q=i+1, thread=ref["thread"], mode=mode, stage=stage,
                                       arm=arm, n=len(ids), chars=chars, hits=hit, groups=len(groups),
                                       complete=complete, every=every))
    return detail, recovery, checks


def summarize(key, arms):
    split, mode, stage = key
    for arm, rows in arms.items():
        baseline = "focus" if arm == "focus_expand" else "base"
        pairs = []
        for a, b in zip(rows, arms[baseline], strict=True):
            assert a["q"] == b["q"]
            pairs.append(dict(thread=a["thread"], complete=a["complete"], baseline=b["complete"]))
        primary = arm == "all" and stage == "matched" and mode in ("unique", "all")
        delta = paired(pairs) if primary else [""]*6
        result = dict(split=split, mode=mode, stage=stage, arm=arm, questions=len(rows))
        for field in ("n", "hits", "groups", "complete", "every"):
            result[field] = sum(row[field] for row in rows)
        yield dict(**result, compared_with=baseline,
                   wins=sum(a["complete"] > a["baseline"] for a in pairs),
                   losses=sum(a["complete"] < a["baseline"] for a in pairs),
                   delta_pp=delta[0], lo_pp=delta[1], hi_pp=delta[2], sign_p=delta[5])


def main(dest):
    detail, recovery, checks = [], [], []
    for split in ("500K", "1M"):
        a, b, c = trial(split)
        detail.extend(a)
        recovery.extend(b)
        checks.extend(c)
    grouped = defaultdict(lambda: defaultdict(list))
    for row in detail:
        grouped[row["split"], row["mode"], row["stage"]][row["arm"]].append(row)
    dest.mkdir(parents=True, exist_ok=True)
    write(dest, "summary.csv", [r for k, arms in grouped.items() for r in summarize(k, arms)])
    write(dest, "by-question.csv", detail)
    write(dest, "recovery.csv", recovery)
    write(dest, "checks.csv", checks)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]))
