"""Pack whole cited evidence before viewing any BEAM grades."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import CAUTION, HEADER
from repeat import PREFIX, unpack
from source_inventory import arrangement
from timeline_axes import keywords

CONTROLS = ("linked", "source", "prior", "direct")
ARMS = ("independent", "event", "flat", "Pair")
EXTRA = ("frozen", "narrow", "flat", "Pair")


def anchors(path, kind):
    return (
        {tuple(addr) for addr in path["pairs"][path[kind][0]]} if path[kind] else set()
    )


def features(bank, obs, old, new, path, queries):
    earlier = {tuple(r[:2]): r for r in old["rows"]}
    second = {tuple(r[:2]): r for r in new["rows"]}
    assert all(earlier[k] == second[k] for k in earlier.keys() & second.keys())
    pool = earlier | second
    for k, j in sorted(anchors(path, "joint") | anchors(path, "flat")):
        pool[k, j] = [k, j, 0, len(bank[k][j][2])]
    text = {(k, j): bank[k][j][2][a:b] for k, j, a, b in pool.values()}
    tokens = {key: keywords(t) for key, t in text.items()}
    freq = Counter(term for ws in tokens.values() for term in ws)
    fixed = {key for key in earlier if CAUTION.search(text[key]) or obs[key[0]][key[1]]}
    best = defaultdict(float)
    guards = set()
    solo = set()
    for q in queries:
        if not q:
            continue
        eligible = []
        for key, ws in tokens.items():
            overlap = len(q & ws)
            if not overlap:
                continue
            score = overlap / math.sqrt(4 + len(ws))
            best[key] = max(best[key], score)
            if overlap >= 2:
                eligible.append((score, key in earlier, key))
        if eligible:
            guards.add(max(eligible)[2])
        if len(eligible) == 1:
            solo.add(eligible[0][2])

    def value(key):
        ws = tokens[key]
        novelty = math.fsum(1 / math.sqrt(freq[w]) for w in sorted(ws))
        return (
            (novelty + 3 * best[key] + int(key in earlier and key in second))
            / math.sqrt(20 + len(text[key])),
            key in earlier,
            key,
        )

    ranking = sorted(pool, key=value)
    return pool, text, ranking, fixed, guards, solo


def trim(pool, text, ranking, mandatory, required, limit):
    live = set(pool)
    counts = Counter(text.values())
    turns = Counter(k for k, j in live)
    plain = len(HEADER["lines"]) + sum(len(t) + 1 for t in text.values())
    repeat = len(PREFIX) + sum(
        len(t) + 1 + (n - 1) * (1 + min(5, len(t))) for t, n in counts.items()
    )
    for addr in ranking:
        if min(plain, repeat) <= limit:
            break
        k = addr[0]
        if addr in mandatory or (k in required and turns[k] == 1):
            continue
        t = text[addr]
        plain -= len(t) + 1
        repeat -= 1 + (len(t) if counts[t] == 1 else min(5, len(t)))
        turns[k] -= 1
        counts[t] -= 1
        live.remove(addr)
    if min(plain, repeat) > limit:
        return None
    assert mandatory <= live and required <= {k for k, j in live}
    return {
        "mode": "repeat" if repeat < plain else "lines",
        "rows": arrangement([pool[x] for x in live]),
        "new": [],
    }, min(plain, repeat)


def pack(bank, old, path, bundle, arm, limit=32000):
    pool, text, ranking, fixed, guards, _solo = bundle
    required = {r[0] for r in old["rows"]}
    keep = fixed.copy()
    if arm != "independent":
        keep.update(guards)
    if arm in ("Pair", "flat"):
        keep.update(anchors(path, "joint" if arm == "Pair" else "flat"))
    choice = trim(pool, text, ranking, keep, required, limit)
    if choice is None:
        page = old
    else:
        page, expected = choice
        assert unpack(bank, page)[0] == expected <= limit
    return page, choice is None


def reserve_shortest(text, locked, required):
    keep = set(locked)
    uncovered = required - {k for k, _ in keep}
    for key in sorted(text, key=lambda k: (len(text[k]), k)):
        if key[0] in uncovered:
            keep.add(key)
            uncovered.remove(key[0])
    if uncovered:
        raise ValueError("unavailable source")
    return keep


def minimal(bank, old, path, bundle, arm, limit=32000, repair=False):
    pool, text, ranking, fixed, _, solo = bundle
    prior = {tuple(row[:2]) for row in old["rows"]}
    required = {k for k, j in prior}
    # Keep the best half of the earlier ranking ahead of any extra offers.
    earlier = [x for x in ranking if x in prior]
    preferred = set(earlier[len(earlier) // 2 :])
    ordered = sorted(ranking, key=lambda x: x in preferred)
    pair = anchors(path, "flat" if arm == "flat" else "joint")
    for step, locked in enumerate((fixed | solo | pair, fixed | solo)):
        choice = trim(pool, text, ordered, locked, required, limit)
        if choice is None and repair:
            seed = reserve_shortest(text, locked, required)
            choice = trim(pool, text, ordered, seed, required, limit)
        if choice is not None:
            page, cost = choice
            assert unpack(bank, page)[0] == cost <= limit
            return page, step
    return old, 2


def widen(old, second, direct):
    ids = {r[0] for r in old["rows"]}
    pool = {tuple(r[:2]): r for r in second["rows"]}
    existing = {tuple(r[:2]) for r in old["rows"]}
    for row in direct["rows"]:
        key = tuple(row[:2])
        if row[0] in ids and key not in existing:
            pool.setdefault(key, row)
    return {"rows": list(pool.values())}


def stats(bank, old, page, path, bundle, fallback):
    _, _, _, _, guards, solo = bundle
    held = {(k, j) for k, j, a, b in page["rows"] if a == 0 and b == len(bank[k][j][2])}
    visible = {tuple(r[:2]) for r in page["rows"]}
    earlier = {tuple(r[:2]) for r in old["rows"]}

    def intact(kind):
        pair = anchors(path, kind)
        return int(bool(pair) and pair <= held)

    return {
        "chars": unpack(bank, page)[0],
        "routed": int(bool(bundle[0])),
        "fallback": int(fallback),
        "events": len(guards),
        "kept": len(guards & visible),
        "sole": len(solo),
        "sole_lost": len(solo - visible),
        "joint": intact("joint"),
        "ordinary": intact("flat"),
        "added": len(visible - earlier),
        "removed": len(earlier - visible),
    }


def run(s, saved, previous, notes, out, extra=False):
    arms = EXTRA if extra else ARMS
    if extra:
        verify(notes, out.parent, "seal.csv", "preserve-paths")
    base = out / "base"
    verify(notes, base, "offers.csv", "preserve-paths")
    verify(notes, base, "seal.csv", "chain-gaps")
    verify(notes, base, "inventory.csv", "measure-paths")
    verify(notes, previous, "seal.csv", "path-admission/reopen")
    verify(notes, saved / "ground", "inputs.csv", "event-equivalence/ground")
    pairs = load(saved / "ground/text.json")
    proposals = defaultdict(dict)
    for r in load(saved / "ground/rows.json"):
        proposals[r["name"]][r["i"]] = keywords(pairs[r["ab"]][1])
    paths = load(base / "offers.json")
    graphs, _ = checks(notes)
    files = []
    stats_rows = []
    (out / "pack").mkdir()
    for file in sorted((base / "pack").glob("*.json")):
        scope = file.stem
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        before = load(file)
        second = load(previous / "pack" / file.name)
        obs = load(base / "observations" / file.name)
        frozen = load(out.parent / "pack" / file.name) if extra else {}
        pages = {}
        for name, record in before.items():
            old = record["prior"]
            assert old == second[name]["prior"]
            path = paths[name]
            pages[name] = {k: record[k] for k in CONTROLS}
            pages[name]["second"] = other = second[name]["Pair"]
            log = {"name": name}
            bundle = (
                features(bank, obs, old, other, path, proposals[name].values())
                if name in proposals
                else ({}, {}, [], set(), set(), set())
            )
            wide = bundle
            if extra and name in proposals:
                wide = features(
                    bank,
                    obs,
                    old,
                    widen(old, other, record["direct"]),
                    path,
                    proposals[name].values(),
                )
            for arm in (*arms, "second", "prior"):
                step = 0
                use = wide if extra and arm in ("flat", "Pair") else bundle
                if arm == "frozen":
                    pages[name][arm] = frozen[name]["Pair"]
                elif arm in arms:
                    if name in proposals:
                        if extra:
                            pages[name][arm], step = minimal(
                                bank, old, path, use, arm, repair=out.name == "retry"
                            )
                        else:
                            pages[name][arm], fallback = pack(bank, old, path, use, arm)
                            step = 2 if fallback else 0
                    else:
                        pages[name][arm] = old
                info = stats(bank, old, pages[name][arm], path, use, step == 2)
                if extra:
                    info["relaxed"] = int(step == 1)
                log.update({arm + "_" + k: v for k, v in info.items()})
            stats_rows.append(log)
        dest = out / "pack" / file.name
        dest.write_text(json.dumps(pages, separators=(",", ":")))
        files.append(dest)
        print(scope, flush=True)
    assert len(files) == 100 and len(stats_rows) == 2000 and len(proposals) == 295
    save(out / "paths.csv", stats_rows)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    args = list(map(Path, sys.argv[1:]))
    run(*args, extra=args[-1].name in ("minimal", "retry"))
