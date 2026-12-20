"""Trade new discussions for completion of existing source excerpts."""

import sys
from itertools import zip_longest
from pathlib import Path

from identity_slots_dates import verify
from measure import save
from prewrite import encode, fill, retained
from reader import load
from session_gap import STUDY as PRIOR
from session_gap import build

STUDY = "temporal-intact"
ARMS = ("opening", "both_pages", "finish", "weave", "linked")


def incomplete(bank, rows):
    whole = {k for k, j, a, b in rows if a == 0 and b == len(bank[k][j][2])}
    return {(k, j) for k, j, a, b in rows if k not in whole}


def schedules(todo, rank, pool):
    revisit = [k for k in rank if k in todo]
    others = [k for k in pool if k not in todo]
    first = (revisit + others)[:192]
    weave = [k for pair in zip_longest(revisit, others) for k in pair if k is not None][
        :192
    ]
    return first, weave


def credit(key, words, heads, want, idf):
    here = words[key]
    anchor = here & want
    if not anchor:
        return 0
    context = words[heads[key]]
    covered = anchor | (context & want) if here & context else anchor
    return sum(idf[t] for t in sorted(covered))


def run(s, notes, base, prior, old, out):
    verify(notes, old, "seal.csv", PRIOR)
    stats = []
    previous = {}

    def refine(name, bank, start, rank, pool, words, heads, want, idf, options):
        if not previous:
            previous.update(load(old / "pack" / (name.rsplit("-", 1)[0] + ".json")))
        assert options == previous.pop(name)
        before = len(encode(bank, start)[0])
        need = incomplete(bank, start)
        todo = {k for k, _ in need}
        assert len(need) == len(todo)
        first, weave = schedules(todo, rank, pool)
        linked = sorted(weave, key=lambda k: -credit(k, words, heads, want, idf))
        results = {"opening": options["opening"], "both_pages": options["both_pages"]}
        for arm, order in zip(ARMS[2:], (first, weave, linked), strict=True):
            assert len(order) <= 192 and set(order) <= set(rank) | set(pool)
            rows, cost = fill(bank, start, order, want, idf, finish=need)
            assert retained(start, rows) and before <= 16000 and cost <= 16000
            assert len(encode(bank, rows)[0]) == before + cost
            results[arm] = rows
        for arm, rows in results.items():
            if arm == "opening":
                continue
            partial = {k for k, _ in incomplete(bank, rows)}
            assert partial <= todo
            stats.append(
                {
                    "name": name,
                    "method": arm,
                    "clipped": len(todo),
                    "completed": len(todo - partial),
                    "new": len({x[0] for x in rows} - set(rank)),
                    "chars": len(encode(bank, rows)[0]),
                }
            )
        return results

    build(s, notes, base, prior, out, refine=refine)
    assert not previous and len(stats) == 8000
    save(out / "allocation.csv", stats)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
