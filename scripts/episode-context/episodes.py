"""Attach context without merging claims or exposing gold evidence to retrieval."""

import json
import re
import sys
from collections import Counter
from functools import cache, lru_cache
from pathlib import Path
from types import SimpleNamespace

from acquire import REVISION, signals
from build import CONTROLS, GENERIC
from clauses import csv_rows
from identity_slots_dates import verify
from layout import queue
from legend import cost, raw
from measure import save, sha
from packet import bank_for, checks
from pools import alternate
from reader import load
from reading import CAUTION
from source_inventory import arrangement
from timeline_axes import keywords

ARMS = ("independent", "flat", "guided", "Pair", "globalAge", "targeted")
PRONOUN = re.compile(
    r"^(?:she|he|they|it|that|this|these|those|then|also|but|so|which|when|after|before)\b",
    re.IGNORECASE,
)
TIME = re.compile(
    r"\d|\b(?:today|yesterday|tomorrow|last|next|later|earlier|ago)\b", re.IGNORECASE
)


def table(path):
    rows = csv_rows(path)
    assert [int(r["bin"]) for r in rows] == list(range(257))
    assert all(
        float(r["propertyOnly"]) == float(r["retained"]) == 1
        and 0.25 <= float(r["context"]) <= 1
        for r in rows
    )
    return [float(r["context"]) for r in rows]


def priority(x, method, ages):
    if method == "globalAge" or (method == "targeted" and not x.anchor):
        return ages[x.age]
    return 1.0


def rerank(order, info, mode, ages):
    return [
        a
        for i, a in sorted(
            enumerate(order),
            key=lambda z: -(priority(info[z[1]], mode, ages) / (12 + z[0])),
        )
    ]


def classify(index, obs):
    count = len(index.bank)

    @cache
    def info(addr):
        k, j = addr
        t = index.bank[k][j][2]
        kinds = {a for a, b in signals(index, obs, k, j)}
        if TIME.search(t):
            kinds.add("time")
        return SimpleNamespace(
            text=t,
            terms=keywords(t),
            kinds=kinds,
            anchor=bool(kinds),
            age=round(256 * (count - index.pos[k] - 1) / max(1, count - 1)),
        )

    return info


def context(bank, info, seeds, kept, want):
    ranked = []
    for i, (k, j) in enumerate(seeds):
        src = info((k, j))
        for h in (j - 1, j + 1):
            key = k, h
            if not 0 <= h < len(bank[k]) or key in kept:
                continue
            other = info(key)
            if len(other.text) > 480 or not other.terms:
                continue
            missing = other.kinds - src.kinds
            lead = bool(PRONOUN.match(src.text if h < j else other.text))
            overlap = bool((src.terms & other.terms) or (want & other.terms))
            if not (missing or lead):
                continue
            score = (1 + 2 * lead + 2 * overlap + len(missing)) / (12 + i)
            ranked.append((-score, key))
    return list(dict.fromkeys(key for v, key in sorted(ranked)))


@lru_cache(maxsize=65536)
def tokens(text):
    return cost(text.replace("\n", "␊").replace("\r", "␍") + "\n")


def exchange(bank, old, chars, cap, remove, order, info):
    # Bound the swap. Estimate prices per line, then charge the serialized result.
    selected = []
    bytes_used = units = 0
    for key in order:
        text = info[key].text
        if bytes_used + len(text) + 1 > 2400:
            continue
        selected.append(key)
        bytes_used += len(text) + 1
        units += tokens(text)
        if len(selected) == 16:
            break
    while selected:
        n = 0
        need = bytes_used + chars - 32000
        needtok = units
        while n < len(remove) and (need > 0 or needtok > 0):
            _, s, t = remove[n]
            need -= s
            needtok -= t
            n += 1
        if need <= 0 and needtok <= 0:
            omit = {key for key, _, _ in remove[:n]}
            rows = [r for r in old["rows"] if tuple(r[:2]) not in omit]
            rows.extend([k, j, 0, len(info[k, j].text)] for k, j in selected)
            page = {**old, "rows": arrangement(rows)}
            body = raw(bank, page)
            tot = cost(body)
            if tot <= cap and len(body) <= 32000:
                return page, selected, n, tot, len(body)
        text = info[selected.pop()].text
        bytes_used -= len(text) + 1
        units -= tokens(text)
    return old, [], 0, cap, chars


def construct(bank, old, route, want, fn, ages, cap, chars):
    rows = old["rows"]
    oldkeys = {tuple(r[:2]) for r in rows}
    turns = {k for k, j in oldkeys}
    available = set(oldkeys)
    addresses = {tuple(r[:2]): r for r in rows}
    assert len(available) == len(rows)
    texts = {a: fn(a).text[r[2] : r[3]] for a, r in addresses.items()}
    freq = Counter(texts.values())
    fixed = set()
    best = {}
    merit = {}
    for a in addresses:
        x = fn(a)
        k, j = a
        score = 2 * len(want & x.terms) + x.anchor + 1 / (1 + j)
        merit[a] = score
        if k not in best or score > merit[best[k]]:
            best[k] = a
        if (
            x.terms & want
            or CAUTION.search(texts[a])
            or REVISION.search(texts[a])
            or freq[texts[a]] > 1
            or x.anchor
        ):
            fixed.add(a)
    linked = [tuple(route["paths"][i][0]) for i in route["joint"]]
    fixed.update(linked)
    fixed.update(best.values())
    omit = [
        (a, len(texts[a]) + 1, tokens(texts[a]))
        for a in sorted(available - fixed, key=lambda a: (merit[a], -len(texts[a]), a))
    ]
    direct = queue(route, "independent")
    flat = queue(route, "flat")
    guided = queue(route, "Pair")
    seeds = list(
        dict.fromkeys(linked + sorted(best.values(), key=lambda a: (-merit[a], a)))
    )[:48]
    neighbors = context(bank, fn, seeds, oldkeys, want)
    joined = alternate(neighbors, guided)
    info = {key: fn(key) for key in set(joined + direct + flat)}
    orders = {"independent": direct, "flat": flat, "guided": guided, "Pair": joined}
    for m in ("globalAge", "targeted"):
        orders[m] = rerank(joined, info, m, ages)
    results = {}
    stats = {
        "links": len(route["paths"]),
        "live": int(bool(route["joint"])),
        "different": int(route["joint"] != route["flat"]),
        "neighbors": len(neighbors),
    }
    memo = {}
    picks = {}
    destinations = {tuple(route["paths"][i][1]) for i in route["joint"]}
    for m, order in orders.items():
        key = tuple(order)
        if key not in memo:
            memo[key] = exchange(bank, old, chars, cap, omit, order, info)
        page, picked, n, t, c = memo[key]
        assert turns <= {r[0] for r in page["rows"]} and t <= cap and c <= 32000
        results[m] = page
        picks[m] = set(picked)
        for field, value in {
            "tokens": t,
            "chars": c,
            "removed": n,
            "added": len(picked),
            "local": len(set(neighbors) & picks[m]),
            "linked": len(destinations & picks[m]),
            "anchors": sum(info[a].anchor for a in picked),
        }.items():
            stats[m + "_" + field] = value
    for m in orders:
        stats[m + "_change"] = int(picks[m] != picks["Pair"])
    return results, stats


def run(s, notes, base, space, out):
    for where, file, study in [
        (base, "seal", "chain-gaps"),
        (base, "index", "action-index"),
        (base, "inventory", "measure-paths"),
        (space, "headers-seal", "timeline-space"),
        (out, "offers-seal", "timeline-space"),
    ]:
        verify(notes, where, file + ".csv", study)
    limits = load(space / "headers.json")
    ages = table(out / "scores.csv")
    offers = load(out / "offers.json")
    graphs, _ = checks(notes)
    (out / "pack").mkdir()
    files = []
    paths = []
    for p in sorted((base / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", p.stem, graphs[p.stem])
        index = SimpleNamespace(
            bank=bank,
            cues=load(base / "actions" / p.name),
            pos={k: i for i, k in enumerate(bank)},
        )
        info = classify(index, load(base / "observations" / p.name))
        qs = load(s / "beam-m3-2026-12-17/data" / p.stem / "blind.json")
        pages = {}
        for name, prev in load(p).items():
            q = qs[int(name.rsplit("-", 1)[1]) - 1]["question"]
            cap, _, _, chars = limits.pop(name)
            route = offers.pop(name)["blend"]
            rows, stats = construct(
                bank,
                prev["prior"],
                route,
                keywords(q) - GENERIC,
                info,
                ages,
                cap,
                chars,
            )
            paths.append({"name": name, "ceiling": cap, **stats})
            pages[name] = {m: prev[m] for m in CONTROLS} | rows
        fn = out / "pack" / p.name
        fn.write_text(json.dumps(pages, separators=(",", ":")))
        files.append(fn)
        print(p.stem, flush=True)
        info.cache_clear()
    assert len(paths) == 2000 and not limits and not offers
    save(out / "paths.csv", paths)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv", out / "scores.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
