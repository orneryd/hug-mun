"""Provisional identity search and a protected dated candidate set."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from agreement_cypher import write_batches
from choice_gate import freeze
from choice_graph import project
from choice_ingest import rows
from choice_reader import payload, prepare, run, shortlist
from clauses import csv_rows
from independent_search import terms
from measure import save
from parallel_search import structured
from question_audit import valid
from reader import digest
from window_pack import questions
from witness_gate import requests


def matchers(ask, side):
    _, words, fields = ask
    x = fields[side]
    if not valid(x):
        return set(), set()
    action = set(terms(words[x["action"] - 1]))
    other = {
        w
        for w in terms(structured(words, fields, side, True))
        if w.isalpha() and len(w) > 2
    }
    return action, other - action


def links(bank, identities, dates, action, other):
    """Support is a ranking hint only. Do not resolve contradictory candidate dates."""
    bags = {j: set(terms(bank[j]["text"])) for j in set(identities + dates)}
    direct = {j for j, bag in bags.items() if action & bag and other & bag}
    if any(bank[j]["blocked"] or len(bank[j]["dates"]) > 1 for j in direct):
        return []
    if len({tuple(d[:3]) for j in direct for d in bank[j]["dates"]}) != 1:
        return []
    return [
        (i, j)
        for i in identities
        if i in direct
        for j in dates
        if j in direct and other & bags[i] & bags[j]
    ]


def promote(order, supported):
    return [i for i in order if i in supported] + [
        i for i in order if i not in supported
    ]


def join(db, ledger, s, notes, lab):
    asks = questions(s, notes)
    uids = {
        id(x): i
        for i, x in enumerate(
            (x for g in ledger.values() for items in g.values() for x in items), 1
        )
    }
    edges = []
    sides = []
    for row in rows(notes):
        n = row["name"]
        group = ledger[n.rsplit("-", 1)[0]]
        bank = [a for t in row["turns"].split() for a in group[t]]
        targets = requests(asks[n])
        dated = [i for i, a in enumerate(bank) if a["dates"]]
        date_lists = shortlist([bank[i] for i in dated], targets, 12)
        all_lists = shortlist(bank, targets, 12)
        for k, (side, ds, ids) in enumerate(
            zip("ab", date_lists, all_lists, strict=True)
        ):
            slot = len(sides) + 1
            options = [dated[i] for i in ds[:6]]
            for i, j in links(bank, ids[:6], options, *matchers(asks[n], side)):
                edges.append(
                    {"slot": slot, "a": uids[id(bank[i])], "b": uids[id(bank[j])]}
                )
            sides.append((n, k, ds[:6], [uids[id(bank[i])] for i in options]))
    assert len(sides) == 400
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (a:Assertion {uid:x.a})
    MATCH (b:Assertion {uid:x.b}) CREATE (a)-[:POSSIBLE_SUPPORT {slot:x.slot}]->(b)""",
        edges,
    )
    observed = db.run("""MATCH (a:Assertion)-[r:POSSIBLE_SUPPORT]->(b:Assertion)
    RETURN r.slot,a.uid,b.uid""")
    assert sorted(map(tuple, observed)) == sorted(
        (r["slot"], r["a"], r["b"]) for r in edges
    )
    support = defaultdict(set)
    counts = defaultdict(int)
    for slot, a, b in observed:
        support[slot].add(b)
        counts[slot] += int(a != b)
    result = []
    proof = []
    for slot, (n, k, ds, options) in enumerate(sides, 1):
        keep = [i for i, uid in zip(ds, options, strict=True) if uid in support[slot]]
        order = promote(ds, keep)
        proof.append({"original": ds, "support": keep, "expected": order})
        result.append(
            {
                "name": n,
                "side": k,
                "supported": len(keep),
                "cross": counts[slot],
                "changed": int(order != ds),
                "order": " ".join(map(str, order)),
            }
        )
    save(lab / "order.csv", result)
    (lab / "rankings.json").write_text(json.dumps(proof))


def reordered(s, notes, lab):
    order = {
        (x["name"], int(x["side"])): list(map(int, x["order"].split()))
        for x in csv_rows(lab / "order.csv")
    }
    for n, q, targets, bank, lists in prepare(s, notes, lab):
        if q:
            changed = [order.pop((n, i)) for i in range(2)]
            for old, new in zip(lists, changed, strict=True):
                assert sorted(old) == sorted(new)
            lists = changed
        yield n, q, targets, bank, lists
    assert not order


def reuse(s, notes, lab):
    old = {
        (r["name"], int(r["side"])): r
        for r in csv_rows(notes / "temporal-assertion-choice/choices.csv")
    }
    cache = lab / "answers"
    cache.mkdir(exist_ok=True)
    fresh = 0
    for n, q, targets, bank, lists in reordered(s, notes, lab):
        for i, (t, ids) in enumerate(zip(targets, lists, strict=True)):
            p = payload(q, t, [bank[j] for j in ids], not q)
            r = old.pop((n, i))
            if digest(p) != r["request"]:
                fresh += 1
                continue
            data = {
                "choice": r["choice"],
                "request": r["request"],
                "tokens": int(r["tokens"]),
                "chars": int(r["chars"]),
            }
            (cache / f"{n}-{i}.json").write_text(json.dumps(data))
    assert not old
    print("changed prompts", fresh)


if __name__ == "__main__":
    step = sys.argv[1]
    s, notes, lab = map(Path, sys.argv[2:])
    if step == "graph":
        project(lab, lambda db, ledger: join(db, ledger, s, notes, lab))
        reuse(s, notes, lab)
    elif step == "infer":
        run(s, notes, lab, reordered)
    elif step == "seal":
        freeze(s, notes, lab, reordered, ("order.csv",))
    else:
        raise ValueError(step)
