"""Exploratory attrition check after scoring. Never changes a ranking."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from axes_trial import excerpt
from field_history import companion, matches
from field_trial import prepare, proposals
from fields_ingest import STAMP
from frame_infer import questions, sources
from measure import save
from reader import load
from resolve_audit import labels
from shared_frame import fits


def audit(prior, ref, prev, lab, b, n):
    fn = ref.parent / "temporal-frames"
    packets = load(prev / "split/packets.json")
    rows = load(lab / "predictions.json")
    inventory = list(sources(prior, ref))
    raw = {(s, x["turn"]) for s, _, _, x in inventory}
    gold = {}
    missing = Counter()
    checked = set()
    for name, _, turns, g in labels(b):
        scope = name.rsplit("-", 1)[0]
        gold[name] = g
        if scope not in checked:
            for s, _, text, x in inventory:
                if s == scope:
                    t = turns[x["turn"] - 1]
                    assert t["role"] == "user" and text in t["content"], (s, x["turn"])
            checked.add(scope)
        if g:
            for target in g:
                if not any((scope, t) in raw for t in target):
                    num = sum(
                        bool(m[1] or m[5])
                        for t in target
                        for m in STAMP.finditer(turns[t - 1]["content"])
                    )
                    missing["absent"] += 1
                    missing[("zero", "one", "multiple")[min(num, 2)]] += 1
    assert len(checked) == 100
    save(n / "missing.csv", [missing])
    summary = []
    for model in ("qwen", "luna"):
        data = proposals(inventory, "statements", model, fn, lab)
        records = prepare(data, [], defaultdict(Counter), Counter())["full"]
        pools = defaultdict(list)
        for x in records.values():
            pools[x["scope"]].append(x)
        query = {
            k: c
            for k, _, _, c in proposals(questions(prev, ref), "queries", model, fn, lab)
        }
        c = Counter()
        for row in rows:
            name = row["name"]
            if not gold[name]:
                continue
            scope = name.rsplit("-", 1)[0]
            pool = pools[scope]
            pairs = [(x, y) for x in pool if (y := companion(x, pool))]
            for i, side in enumerate(row["sides"]):
                key = name + "AB"[i]
                ranks = side["views"]["hybrid"]
                target = gold[name][i]
                q = query.get(key)
                c["mapped"] += 1
                c["parsed"] += int(key in query)
                c["accepted_question"] += int(bool(q))
                c["both_linked_turns_ranked"] += int(
                    any(a["turn"] in ranks and b["turn"] in ranks for a, b in pairs)
                )
                c["both_linked_spans_visible"] += int(
                    any(
                        all(
                            x["turn"] in ranks
                            and all(
                                t in excerpt(packets[name]["evidence"], x["turn"])
                                for t in x["quotes"]
                            )
                            for x in pair
                        )
                        for pair in pairs
                    )
                )
                ranked = [x for x in pool if x["turn"] in ranks]
                compatible = [x for x in ranked if q and fits(q, x, False)]
                c["ranked_neighbor"] += int(any(len(x["quotes"]) > 1 for x in ranked))
                c["compatible_neighbor"] += int(
                    any(len(x["quotes"]) > 1 for x in compatible)
                )
                c["matching_neighbor"] += int(
                    any(len(x["quotes"]) > 1 and matches(q, x) for x in compatible)
                )
                c["target_in_pool"] += int(any((scope, t) in raw for t in target))
                c["target_ranked"] += int(bool(target.intersection(ranks)))
                c["target_ranked_in_pool"] += int(
                    any((scope, t) in raw for t in target.intersection(ranks))
                )
                c["target_ranked_ingested"] += int(
                    any(x["turn"] in target for x in ranked)
                )
                c["also_query"] += int(
                    bool(q) and any(x["turn"] in target for x in ranked)
                )
                c["also_core"] += int(any(x["turn"] in target for x in compatible))
                c["also_content"] += int(
                    any(x["turn"] in target and matches(q, x) for x in compatible)
                )
        summary.append(dict(model=model, **c))
    save(n / "audit.csv", summary)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
