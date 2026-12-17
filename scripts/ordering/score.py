"""Replay selection and paired scoring using frozen, text-free inputs."""
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import random
from statistics import median
import sys

from select_timeline import candidates

STUDY = Path(__file__).resolve().parents[2] / "notes/ai-generated/ordering"
SEED = 20261217
DRAWS = 20_000


def score(groups, selected, strict=True):
    """Each group needs any of its cited sources. Resolve ambiguous IDs explicitly."""
    def covered(options):
        return bool(options) and (set(options) <= selected if strict else bool(selected.intersection(options)))
    hit = sum(any(covered(opts) for opts in group) for group in groups)
    return hit, int(hit == len(groups)), int(all(covered(opts) for group in groups for opts in group))


def paired(rows):
    diffs = defaultdict(int)
    for r in rows:
        diffs[r["thread"]] += r["complete"] - r["baseline"]
    values = list(diffs.values())
    n = len(values)
    assert len(rows) == 2*n
    rng = random.Random(SEED)
    samples = sorted(sum(rng.choices(values, k=n)) for _ in range(DRAWS))
    plus, minus = sum(v > 0 for v in values), sum(v < 0 for v in values)
    m = plus + minus
    p = min(1., 2*sum(math.comb(m,i) for i in range(min(plus, minus)+1))/(2**m))
    return [round(100*d/len(rows), 3) for d in [sum(values), samples[499], samples[19499]]] + [plus, minus, p]


def read(split, name):
    return json.loads((STUDY / "inputs" / f"{split}-{name}.json").read_text())


def trial(split):
    inputs = read(split, "inputs")
    plans = [candidates(**f) for f in inputs]
    refs = read(split, "references")
    assert len(refs) == len(plans) == 70
    assert Counter(r["thread"] for r in refs).most_common()[-1][1] == 2
    assert len(set(r["thread"] for r in refs)) == 35
    rows = []
    for q,(f,arms,ref) in enumerate(zip(inputs, plans, refs, strict=True), 1):
        groups = ref["groups"]
        assert groups and all(groups)
        assert all(0 <= i < len(f['costs']) for g in groups for opts in g for i in opts)
        for mode in (["all"] if split == "500K" else ["unique", "lower", "upper"]):
            if mode == "unique" and ref["ambiguous"]:
                continue
            strict = mode != "upper"
            baseline = score(groups,set(arms["early_ranked"]),strict)[1]
            for method,pos in arms.items():
                cost = sum(f["costs"][i] for i in pos)
                assert pos == sorted(set(pos)) and cost <= 20_000
                hit,complete,all_ids = score(groups,set(pos),strict)
                rows.append(dict(split=split, mode=mode, q=q, thread=ref["thread"], method=method,
                                 hit=hit, groups=len(groups), complete=complete, all_ids=all_ids,
                                 messages=len(pos), chars=cost, baseline=baseline))
    return rows


def write(folder, filename, rows):
    with (folder/filename).open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main(folder, splits):
    folder.mkdir(exist_ok=True,parents=True)
    results = [r for split in splits for r in trial(split)]
    summary = []
    groups = defaultdict(list)
    for row in results:
        groups[row['split'],row['mode'],row['method']].append(row)
    for (split,mode,method), rows in groups.items():
        def total(key):
            return sum(r[key] for r in rows)
        wins = sum(r["complete"] > r["baseline"] for r in rows)
        losses = sum(r["complete"] < r["baseline"] for r in rows)
        delta = paired(rows) if method == "section_2" else [""]*6
        if mode in ("lower", "upper"):
            delta = [delta[0]] + [""]*5
        summary.append(dict(split=split,mode=mode,method=method,n=len(rows),complete=total("complete"),
                            groups_found=total("hit"),groups=total("groups"),all_ids=total("all_ids"),
                            wins=wins,losses=losses,median_chars=median(r["chars"] for r in rows),
                            max_chars=max(r["chars"] for r in rows),median_messages=median(r["messages"] for r in rows),
                            delta_pp=delta[0],lo_pp=delta[1],hi_pp=delta[2],
                            threads_better=delta[3],threads_worse=delta[4],sign_p=delta[5]))
    write(folder,"by-question.csv",results)
    write(folder,"summary.csv",summary)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    main(Path(sys.argv[1]), sys.argv[2:] or ["500K","1M"])
