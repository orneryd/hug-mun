"""Post hoc: spend a small number of slots only for direct questions to the assistant."""

import json
import sys
from pathlib import Path

from contained import DIRECT, decode
from dialogue_pack import removals, stream
from identity_slots_dates import verify
from independent_search import terms
from legend import cost
from measure import save, sha
from reader import load
from reply_search import focus

from return_pack import ordered

CANDIDATES = ("previous", "plain", "guided")


def create(bank, docs, q, old, previous, row, cap, width):
    if not DIRECT.search(q) or width == 0:
        return {}
    represented = {r[0] for r in old["rows"]}
    rankings = ordered(previous, row)
    choices = {
        m: [k for k in rankings[m] if k in represented][: min(width, 3)]
        for m in CANDIDATES
    }
    n = min(map(len, choices.values()))
    if n == 0:
        return {}
    clips = {}
    for k in sorted(set().union(*choices.values())):
        _, _, u, a = docs[k]
        want = set(terms(q))
        i = focus(u, want, set(), 120)
        clips[k] = [i, focus(a, want, set(terms(u[i : i + 120])), 160)]
    queue = removals(bank, old, q)
    result = {"clips": clips, "choices": choices}
    for limit in (1, 3):
        count = min(n, limit)
        omit = []
        while True:
            plan = {"omit": omit, "limit": 160, "width": count}
            bills = []
            for m in CANDIDATES:
                meta = {"Joint": choices[m], "Flat": choices[m], "clips": clips}
                body, _ = decode(bank, old, docs, meta, plan, "focused")
                bills.append((len(body), cost(body)))
            need = max(x for x, _ in bills) - 32000
            tokens = max(t for _, t in bills) - cap
            if need <= 0 and tokens <= 0:
                result[str(limit)] = plan
                break
            if len(omit) == len(queue):
                break
            while len(omit) < len(queue) and (need > 0 or tokens > 0):
                j, size, price = queue[len(omit)]
                omit.append(j)
                need -= size
                tokens -= price
    return result


def prepare(s, notes, trace, dialogue, out):
    verify(notes, out, "rank-seal.csv", "topic-return")
    verify(notes, dialogue, "seal.csv", "dialogue-links")
    pages = {}
    for scope, _, _, bank, docs, records in stream(s, notes, trace, dialogue):
        f = scope + ".json"
        plans = load(dialogue / "pack" / f)
        for record, row in zip(records, load(out / "rank" / f), strict=True):
            name, q, old, meta, cap = record
            pages[name] = create(
                bank, docs, q, old, meta, row, cap, plans[name]["width"]
            )
    assert len(pages) == 2000
    p = out / "compact.json"
    p.write_text(json.dumps(pages, separators=(",", ":")))
    save(out / "compact-seal.csv", [{"file": p.name, "sha256": sha(p)}])


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
