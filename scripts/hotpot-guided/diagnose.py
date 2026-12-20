"""Post-hoc. Freeze ranks. Use gold titles only to simulate missing evidence."""

import csv
import json
from collections import Counter

from prepare import fold, has, records
from prepare import lines as read_lines
from verify import check

rows = []
examples = {}
for q, line, meta in zip(
    records(True), read_lines("ranks.pred"), read_lines("hot.jsonl"), strict=True
):
    r = json.loads(line)
    m = json.loads(meta)
    assert r["ID"] == m["ID"] == q["id"]
    ss = q["context"]["sentences"]
    names = q["context"]["title"]
    sf = q["supporting_facts"]
    facts = set(zip(sf["title"], sf["sent_id"]))
    gold = set(sf["title"])
    rank = r["Flat"]
    remaining = [
        (i, j)
        for i, j in m["Expanded"]
        if i in rank[:8] and {names[i], names[j]} != gold
    ]
    key = lambda ab, rank=rank: (
        sum(1 / (61 + rank.index(a)) for a in ab),
        -rank.index(ab[0]),
    )
    alt = max(remaining, key=key, default=())
    reject = check(q, m["Witness"], alt)
    row = {
        "id": r["ID"],
        "required": len(facts),
        "alternative": int(bool(alt)),
        "wrongAccepted": int(reject[0] == "accepted"),
        "wasRight": int(bool(r["Both"]) and {names[x] for x in r["Both"][:2]} == gold),
        "accepted": int(r["decision"][0] == "accepted"),
        "two": 0,
        "four": 0,
        "fourAnswer": 0,
        "wholeAnswer": 0,
        "whole": 0,
    }
    if row["accepted"]:
        _, s, t = r["decision"]
        i, j = r["Both"][:2]
        evidence = [(i, s), (j, t)]
        # One immediate neighbor for each endpoint. Prefer preceding text to recover antecedents.
        for a, b in [(i, s), (j, t)]:
            if len(ss[a]) > 1:
                evidence.append((a, b - 1 if b else 1))
        whole = [(a, b) for a in [i, j] for b in range(len(ss[a]))]
        for name, ev in [("two", evidence[:2]), ("four", evidence), ("whole", whole)]:
            row[name] = int(facts <= {(names[a], b) for a, b in ev})
            if name != "two":
                row[name + "Answer"] = row[name] * int(
                    any(has(fold(q["answer"]), fold(ss[a][b])) for a, b in ev)
                )
        label = (
            "neighbor_helped"
            if row["four"] and not row["two"]
            else "wrong_pair"
            if not row["wasRight"]
            else "incomplete"
            if not row["four"]
            else "complete"
        )
        if label not in examples:
            examples[label] = {
                "id": r["ID"],
                "sentences": evidence,
                "selected": [names[i], names[j]],
                "required": sorted(facts),
            }
    rows.append(row)
assert len(rows) == 400
with open("diagnostic.csv", "w") as f:
    w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("support count", Counter(r["required"] for r in rows))
for label, group in [
    ("all", rows),
    (
        "initially correct accepted pairs",
        [r for r in rows if r["wasRight"] and r["accepted"]],
    ),
]:
    print(
        label, len(group), {k: sum(r[k] for r in group) for k in rows[0] if k != "id"}
    )
print(json.dumps(examples, indent=2))
