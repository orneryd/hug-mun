"""Freeze matched-width views with a single shared character and token ceiling."""

import json
import sys
from collections import Counter
from pathlib import Path

from dialogue_pack import TITLE, clean, stream
from identity_slots_dates import verify
from independent_search import terms
from legend import cost, raw
from measure import save, sha
from reader import load
from repeat import unpack
from reply_search import adjacent, focus

RANKS = ("previous", "plain", "feedback", "flat", "guided")


def ordered(previous, row):
    # Fill missing tail positions deterministically. Count fallbacks separately.
    def complete(a, b):
        return list(dict.fromkeys(a + b))

    prior = complete(previous["Joint"], list(previous["clips"]))
    flat = complete(row["flat"], row["expanded"])
    guided = complete(row["joint"], flat)
    choices = dict(
        zip(RANKS, [prior, row["base"], row["expanded"], flat, guided], strict=True)
    )
    assert all(len(set(v)) == len(v) == previous["live"] for v in choices.values())
    return choices


def core(page, plan):
    omit = set(plan["omit"])
    return {**page, "rows": [r for i, r in enumerate(page["rows"]) if i not in omit]}


def excerpts(docs, plan, method):
    width = plan["scale"]
    for k in sorted(plan["orders"][method], key=lambda x: int(x[1:])):
        turn, _, u, a = docs[k]
        i, j = plan["positions"][k]
        assert turn == int(k[1:]) and 0 <= i < len(u) and 0 <= j < len(a)
        yield k, i, u[i : i + 6 * width]
        yield "a" + str(turn + 1), j, a[j : j + 8 * width]


def addendum(docs, plan, method):
    if not plan["orders"][method]:
        return ""
    return TITLE + "".join(
        k.upper() + " " + clean(t) + "\n" for k, _, t in excerpts(docs, plan, method)
    )


def page_for(docs, bank, old, cap, q, previous, row, prior):
    n = prior["width"]
    chosen = {m: keys[:n] for m, keys in ordered(previous, row).items()}
    pos = {}
    wanted = set(terms(q))
    for k in sorted(set().union(*chosen.values())):
        if k in previous["clips"]:
            pos[k] = previous["clips"][k][:2]
        else:
            _, _, u, a = docs[k]
            i = focus(u, wanted, set(), 120)
            j = focus(a, wanted, set(terms(u[i : i + 120])), 160)
            pos[k] = [i, j]
    plan = {"omit": prior["omit"], "orders": chosen, "positions": pos, "scale": 20}
    if not n:
        return plan
    body = raw(bank, core(old, plan))
    room = 32000 - len(body)
    spare = cap - cost(body)
    for scale in range(20, 0, -1):
        plan["scale"] = scale
        options = [addendum(docs, plan, m) for m in RANKS]
        if max(map(len, options)) > room or max(map(cost, options)) > spare + 1:
            continue
        if all(cost(body + t) <= cap for t in options):
            return plan
    raise ValueError("could not retain identical slot counts")


def views(bank, old, docs, plan, cap):
    base = core(old, plan)
    text = raw(bank, base)
    kept = unpack(bank, base)[2]
    for m in RANKS:
        extra = addendum(docs, plan, m)
        full = text + extra
        bill = cost(full)
        assert bill <= cap and len(full) <= 32000
        result = dict(kept)
        if extra:
            lines = extra.removeprefix(TITLE).split("\n")[:-1]
            for line, (k, start, piece) in zip(
                lines, excerpts(docs, plan, m), strict=True
            ):
                key, source = line.split(" ", 1)
                assert (
                    key == k.upper()
                    and source.replace("␊", "\n").replace("␍", "\r") == piece
                )
                result[k] = [*result.get(k, []), (start, start + len(piece), piece)]
        yield m, result, len(full), bill


def run(s, notes, trace, dialogue, out):
    verify(notes, dialogue, "rank-seal.csv", "dialogue-links")
    verify(notes, dialogue, "seal.csv", "dialogue-links")
    verify(notes, out, "rank-seal.csv", "topic-return")
    (out / "pack").mkdir()
    counts = Counter()
    sizes = Counter()
    files = []
    for scope, turns, _, bank, docs, records in stream(s, notes, trace, dialogue):
        f = scope + ".json"
        ranks = load(out / "rank" / f)
        oldplan = load(dialogue / "pack" / f)
        pairs = adjacent(turns, len(turns))
        plans = {}
        for (name, q, old, prev, cap), row in zip(records, ranks, strict=True):
            layout = page_for(docs, bank, old, cap, q, prev, row, oldplan[name])
            assert all(
                (int(k[1:]), int(k[1:]) + 1) in pairs for k in layout["positions"]
            )
            plans[name] = layout
            width = oldplan[name]["width"]
            sizes[layout["scale"] if width else 0] += 1
            counts.update(
                questions=1,
                slots=width,
                empty=int(width == 0),
                candidates=len(row["base"]),
                expanded=int(row["extra"] > 0),
                new_terms=row["extra"],
                changed_pool=int(set(row["expanded"]) != set(row["base"])),
                links=len(row["paths"]),
                gap=sum(int(u[1:]) - int(v[1:]) > 2 for u, v in row["paths"]),
                no_links=int(not row["paths"]),
                guided=int(bool(row["joint"])),
                flat_empty=int(not row["flat"]),
                guided_short=int(len(row["joint"]) < len(row["base"])),
                shortened=int(layout["scale"] < 20),
                guided_change=int(
                    layout["orders"]["guided"] != layout["orders"]["flat"]
                ),
            )
        p = out / "pack" / f
        p.write_text(json.dumps(plans, separators=(",", ":")))
        files.append(p)
        print(scope, flush=True)
    assert counts["questions"] == 2000
    save(out / "routes.csv", [counts])
    save(
        out / "limits.csv",
        [
            {"user": 6 * k, "assistant": 8 * k, "questions": v}
            for k, v in sorted(sizes.items())
        ],
    )
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in [out / "rank-seal.csv", *files]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
