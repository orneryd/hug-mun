"""Replay matched evidence selection and paired scoring without a model or database."""

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "notes/ai-generated/embeddings"
sys.path.insert(0, str(HERE.parent / "scoped"))
from analyze import candidates, fit, paired, read, score, write
from pools import interleave

MODELS = ("mini", "small", "m3", "full")
SPLITS = ("500K", "1M")


def pools(record, size):
    if tuple(record["hits"]) != MODELS:
        raise ValueError("expected four encodings")
    merged = {}
    for model, channels in record["hits"].items():
        hybrid, base, dense, focus = channels
        for row in channels:
            if (
                not 0 < len(row) <= 40
                or len(set(row)) != len(row)
                or any(type(i) is not int or not 0 <= i < size for i in row)
            ):
                raise ValueError("invalid scoped list")
        if base != record["hits"]["mini"][1]:
            raise ValueError("base keyword list changed")
        for variant, words in (("base", base), ("feedback", focus)):
            merged[model, variant] = interleave([hybrid, words, dense])
    cap = min(map(len, merged.values()))
    return {k: row[:cap] for k, row in merged.items()}


def choose(record, feature):
    costs = feature["costs"]
    matched = pools(record, len(costs))
    order = record["order"]
    if set(order) != set().union(*matched.values()) or len(order) != len(set(order)):
        raise ValueError("reranker order mismatch")
    choices = {}
    for (model, policy), row in matched.items():
        keep = set(row)
        rank = [i for i in order if i in keep]
        if policy == "base":
            choices[model, "dense", "top40"] = record["hits"][model][2]
        choices[model, policy, "matched"] = row
        choices[model, policy, "ranked"] = fit(rank, costs, 20000)
        choices[model, policy, "packed"] = candidates(costs, feature["lengths"], rank)["early_rounds"]
    return choices


def trial(split):
    records = json.loads((STUDY / (split + ".json")).read_text())
    features = read(split, "inputs")
    plans = [choose(r, f) for r, f in zip(records, features, strict=True)]
    assert len(plans) == 70
    refs = read(split, "references")
    for i, (plan, f, ref) in enumerate(zip(plans, features, refs, strict=True), 1):
        modes = ["all"] if split == "500K" else ["lower", "upper"]
        if split == "1M" and not ref["ambiguous"]:
            modes.append("unique")
        for (model, policy, stage), positions in plan.items():
            cost = sum(f["costs"][k] for k in positions)
            if stage in ("ranked", "packed"):
                assert cost <= 20000 and positions == sorted(set(positions))
            for mode in modes:
                hit, complete, _ = score(ref["groups"], set(positions), mode != "upper")
                yield {
                    "split": split,
                    "mode": mode,
                    "model": model,
                    "policy": policy,
                    "stage": stage,
                    "q": i,
                    "thread": ref["thread"],
                    "n": len(positions),
                    "chars": cost,
                    "hits": hit,
                    "groups": len(ref["groups"]),
                    "complete": complete,
                }


def summarize(groups):
    for (split, mode, model, policy, stage), rows in groups.items():

        def total(key, rows=rows):
            return sum(r[key] for r in rows)

        base = groups[split, mode, "mini", policy, stage]
        assert len(rows) == (62 if mode == "unique" else 70)
        pairs = []
        for a, b in zip(rows, base, strict=True):
            assert a["q"] == b["q"] and a["thread"] == b["thread"]
            pairs.append({"thread": a["thread"], "complete": a["complete"], "baseline": b["complete"]})
        delta = [""] * 6
        if mode in ("all", "unique") and policy == "feedback" and stage == "packed" and model != "mini":
            delta = paired(pairs)
        yield {
            "split": split,
            "mode": mode,
            "model": model,
            "policy": policy,
            "stage": stage,
            "questions": len(rows),
            "complete": total("complete"),
            "hits": total("hits"),
            "groups": total("groups"),
            "messages": total("n"),
            "wins": sum(r["complete"] > r["baseline"] for r in pairs),
            "losses": sum(r["complete"] < r["baseline"] for r in pairs),
            "delta_pp": delta[0],
            "lo_pp": delta[1],
            "hi_pp": delta[2],
            "sign_p": delta[5],
        }


def main(out):
    detail = [r for s in SPLITS for r in trial(s)]
    groups = defaultdict(list)
    for r in detail:
        groups[tuple(r[k] for k in ("split", "mode", "model", "policy", "stage"))].append(r)
    write(out, "by-question.csv", detail)
    write(out, "summary.csv", list(summarize(groups)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]))
