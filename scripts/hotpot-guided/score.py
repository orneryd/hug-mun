import csv
import json
import sys
from collections import Counter

import numpy as np
from prepare import fold, has, records
from prepare import lines as read_lines


def score(stem):
    rows = []
    for q, meta, line in zip(
        records(True), read_lines("hot.jsonl"), read_lines(stem + ".pred"), strict=True
    ):
        m = json.loads(meta)
        r = json.loads(line)
        assert r["ID"] == q["id"] == m["ID"]
        titles = q["context"]["title"]
        ss = q["context"]["sentences"]
        sf = q["supporting_facts"]
        facts = set(zip(sf["title"], sf["sent_id"], strict=True))
        gold = set(sf["title"])
        rank = r["Flat"]
        accepted = r["decision"][0] == "accepted"
        u = {
            "id": q["id"],
            "n": len(titles),
            "bm": int(r["BM"] > 0),
            "dense": int(r["Dense"] > 0),
            "gold": len(gold),
            "decision": r["decision"][0],
        }

        def hit(ids, gold=gold, titles=titles):
            return int(gold <= {titles[i] for i in ids})

        for kind in ["Literal", "Expanded"]:
            links = m[kind]
            pairs = [(a, b) for a, b in links if a in rank[:8]]
            u[kind + "Edges"] = len(links)
            u[kind + "Exists"] = int(any(map(hit, links)))
            u[kind + "Reachable"] = int(any(map(hit, pairs)))
            for k in [2, 4]:
                u[kind + "Random" + str(k)] = (
                    sum(hit(list(dict.fromkeys([*ab, *rank]))[:k]) for ab in pairs)
                    / len(pairs)
                    if pairs
                    else hit(rank[:k])
                )
        r["Checked"] = r["Both"] if accepted else []
        for name in [
            "Flat",
            "Literal",
            "Joint",
            "Expanded",
            "Both",
            "Fields",
            "Checked",
        ]:
            p = r[name]
            u[name + "Attempt"] = int(bool(p))
            for k in [2, 4]:
                u[name + str(k)] = hit((p or rank)[:k])
                u[name + "Raw" + str(k)] = hit(p[:k])
        u.update(marked=0, complete=0, answer=0, completeAnswer=0)
        if accepted:
            i, j = r["Both"][:2]
            _, s, t = r["decision"]
            evidence = {(titles[i], s), (titles[j], t)}
            u["marked"] = int(evidence <= facts and hit([i, j]))
            u["complete"] = int(facts <= evidence)
            u["answer"] = int(
                any(
                    has(fold(q["answer"]), fold(sentence))
                    for sentence in (ss[i][s], ss[j][t])
                )
            )
            u["completeAnswer"] = u["complete"] * u["answer"]
        rows.append(u)
    assert len(rows) == 400
    print(stem, "decisions", Counter(r["decision"] for r in rows))
    print("Gold pages", Counter(r["gold"] for r in rows))
    with open(stem + ".csv", "w") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(
        {
            k: round(sum(r[k] for r in rows), 3)
            for k in rows[0]
            if k not in ["id", "decision"]
        }
    )
    ix = np.random.default_rng(20261220).integers(0, len(rows), size=(10000, len(rows)))
    with open(stem + "-comparisons.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "method",
                "baseline",
                "slots",
                "higher",
                "lower",
                "delta_pp",
                "lo95_pp",
                "hi95_pp",
            ]
        )
        for a, b in [
            ("Both", "Literal"),
            ("Both", "Flat"),
            ("Literal", "Flat"),
            ("Joint", "Literal"),
            ("Both", "Joint"),
            ("Expanded", "Literal"),
            ("Both", "ExpandedRandom"),
            ("Fields", "Both"),
            ("Checked", "Both"),
            ("Checked", "Flat"),
        ]:
            for k in ["2", "4"]:
                d = np.array([r[a + k] - r[b + k] for r in rows]) * 100
                out = [
                    a,
                    b,
                    k,
                    sum(d > 0),
                    sum(d < 0),
                    *[
                        round(float(v), 3)
                        for v in (d.mean(), *np.quantile(d[ix].mean(1), [0.025, 0.975]))
                    ],
                ]
                w.writerow(out)
                if stem == "ranks":
                    print(*out)


if __name__ == "__main__":
    score(sys.argv[1])
