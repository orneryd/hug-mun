"""Rebuild context selections from numeric graph reads before opening reference labels."""

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "notes/ai-generated/ledger"
sys.path.insert(0, str(HERE.parent / "feedback"))
from evaluate_transfer import prepare
from evaluate_transfer import prior_study as prev
from select_timeline import weave


def expand(ranked, messages, method):
    by_topic = defaultdict(list)
    for pos, (topic, state) in enumerate(messages):
        if topic > pos or topic < 0 or messages[topic][0] != topic:
            raise ValueError("invalid topic")
        positions = by_topic[topic]
        if method != "changes" or not positions or messages[positions[-1]][1] != state:
            positions.append(pos)
    context = []
    for p in ranked:
        same = by_topic[messages[p][0]]
        if method == "adjacent":
            context.extend(k for k in (p - 1, p + 1) if 0 <= k < len(messages))
        else:
            context.append(same[0])
            before = [k for k in same if k < p]
            after = [k for k in same if k > p]
            if before:
                context.append(before[-1])
            if after:
                context.append(after[0])
    original = set(ranked)
    additions = [i for i in dict.fromkeys(context) if i not in original]
    return list(weave(ranked, additions))


def plan(split):
    graphs = json.loads((STUDY / (split + ".json")).read_text())
    assert len(graphs) == 35
    results = []
    for i, (f, _, arms, _, cap) in enumerate(prepare(split)):
        g = graphs[i // 2]
        msg = g["messages"]
        assert len(msg) == len(f["costs"]) and g["topics"] == len({k for k, _ in msg})
        q = g["queries"][i % 2]
        main = arms["m3", "mini", 35]
        rank = main["matched"]
        fused = prev.interleave([rank, arms["mini", "mini", 35]["matched"]])[:cap]

        def pack(order, f=f):
            return prev.candidates(f["costs"], f["lengths"], order)["early_rounds"]

        selections = {
            "base": main["packed"],
            "fusion": pack(fused),
            "fusion_changes": pack(expand(fused, msg, "changes")),
        }
        assert pack(rank) == main["packed"]
        for method in ("changes", "adjacent", "reports"):
            selections[method] = pack(expand(rank, msg, method))
        for method in ("lex", "rrf"):
            topics = set(q["lex"] if method == "lex" else [x[0] for x in q["rrf"]])
            assert len(topics) <= 8 and all(msg[t][0] == t for t in topics)
            inside = [p for p, (t, _) in enumerate(msg) if t in topics]
            selections[method + "_reach"] = inside
            selections[method] = prev.fit(inside, f["costs"], 20000)
        results.append((g["scope"], f["costs"], selections))
    return results


def main(out):
    plans = {s: plan(s) for s in prev.SPLITS}
    detail = []
    groups = defaultdict(list)
    for s, entries in plans.items():
        for i, ((scope, costs, choices), ref) in enumerate(
            zip(entries, prev.read(s, "references"), strict=True), 1
        ):
            assert scope == ref["thread"]
            modes = ["all"] if s == "500K" else ["lower", "upper"]
            if s == "1M" and not ref["ambiguous"]:
                modes.append("unique")
            for mode in modes:
                base = prev.score(ref["groups"], set(choices["base"]), mode != "upper")[1]
                for name, positions in choices.items():
                    assert positions == sorted(set(positions))
                    cost = sum(costs[p] for p in positions)
                    assert cost <= 20000 or name.endswith("_reach")
                    hit, complete, _ = prev.score(ref["groups"], set(positions), mode != "upper")
                    row = {
                        "split": s,
                        "mode": mode,
                        "q": i,
                        "thread": scope,
                        "method": name,
                        "messages": len(positions),
                        "chars": cost,
                        "hits": hit,
                        "groups": len(ref["groups"]),
                        "complete": complete,
                        "baseline": base,
                    }
                    detail.append(row)
                    groups[s, mode, name].append(row)
    summary = []
    for (s, mode, name), rows in groups.items():
        assert len(rows) == (62 if mode == "unique" else 70)
        delta = [""] * 6
        if name == "changes" and mode in ("all", "unique"):
            delta = prev.paired(rows)
        totals = {k: sum(r[k] for r in rows) for k in ("complete", "hits", "groups")}
        summary.append(
            {
                "split": s,
                "mode": mode,
                "method": name,
                "n": len(rows),
                **totals,
                "wins": sum(r["complete"] > r["baseline"] for r in rows),
                "losses": sum(r["complete"] < r["baseline"] for r in rows),
                "empty": sum(not r["messages"] for r in rows),
                "over_budget": sum(r["chars"] > 20000 for r in rows),
                "delta_pp": delta[0],
                "lo_pp": delta[1],
                "hi_pp": delta[2],
                "sign_p": delta[5],
            }
        )
    prev.write(out, "by-question.csv", detail)
    prev.write(out, "summary.csv", summary)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]))
