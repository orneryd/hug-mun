"""Exploratory variant. Keep a line for each existing user source. Add short, linked replies."""

import json
import re
import sys
from pathlib import Path

from contained import HEADER, candidates, core, decode, lines
from dialogue_pack import removals, stream
from identity_slots_dates import verify
from independent_search import terms
from legend import cost, raw
from measure import save, sha
from reader import load
from reply_search import focus

ORDER = re.compile(
    r"\b(?:order|chronolog\w*|sequence|timeline|earliest|latest|before|after|first|last)\b",
    re.IGNORECASE,
)
WIDTH = 112


def build(bank, old, docs, q, order, cap):
    meta = {"Joint": order, "Flat": order, "clips": {}}
    ids, keys = candidates(old, meta)
    wanted = set(terms(q))
    for k in keys["Joint"]:
        _, _, u, r = docs[k]
        meta["clips"][k] = [0, focus(r, wanted, set(terms(u[:144])), WIDTH)]
    queue = removals(bank, old, q)
    omit = []
    page = old
    while True:
        base = raw(bank, page)
        ids, keys = candidates(page, meta)
        assert set(ids) == {r[0] for r in old["rows"]}
        n = 0
        suffix = HEADER
        for _, _, _, extra in lines(docs, meta, ids, keys["Joint"], False, WIDTH):
            if len(suffix + extra) > 32000 // 3 or cost(suffix + extra) > cap // 3:
                break
            suffix += extra
            n += 1
        excess = len(base + suffix) - 32000
        over = cost(base + suffix) - cap
        if not n or (excess <= 0 and over <= 0) or len(omit) == len(queue):
            while n:
                plan = {"width": n, "limit": WIDTH, "omit": omit}
                text, _ = decode(bank, old, docs, meta, plan, "focused")
                if len(text) <= 32000 and cost(text) <= cap:
                    break
                n -= 1
            if not n:
                plan = {"width": 0, "omit": [], "limit": WIDTH}
            return {"guard": bool(ORDER.search(q)), "meta": meta, "plan": plan}
        while len(omit) < len(queue) and (excess > 0 or over > 0):
            j, c, t = queue[len(omit)]
            omit.append(j)
            excess -= c
            over -= t
        page = core(old, omit)


def run(s, notes, trace, dialogue, out):
    verify(notes, out, "routes-seal.csv", "source-balance")
    folder = out / "preserve"
    folder.mkdir()
    seals = []
    for scope, _, _, bank, docs, records in stream(s, notes, trace, dialogue):
        f = scope + ".json"
        ranks = load(out / "wide" / f)
        dst = folder / f
        plans = {
            k: build(bank, old, docs, q, ranks[k]["guided"], cap)
            for k, q, old, _, cap in records
            if k in ranks
        }
        dst.write_text(json.dumps(plans, separators=(",", ":")))
        seals.append({"file": "preserve/" + f, "sha256": sha(dst)})
        print(scope, flush=True)
    save(out / "preserve-seal.csv", seals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
