"""Predicate-local role comparison. Search results are never promoted to database facts."""

import math
from collections import Counter

from independent_search import STOP
from timeline_axes import index, keywords, match

METHODS = ("lexical", "lemma", "roles", "cautious", "unique")


def compare(a, b, same):
    """A missing field earns no agreement. Never combine two predicate frames."""
    u, action, v, mods, days, risk, owner = a
    x, other, y, attrs, dates, hedge, owned = b
    if action != other or not action:
        return 0, False, False
    actor = bool(u and u == x)
    obj = bool(v and v == y)
    conflict = bool(
        hedge
        or u
        and x
        and u != x
        or v
        and y
        and v != y
        or mods
        and attrs
        and set(mods).isdisjoint(attrs)
        or days
        and dates
        and set(days).isdisjoint(dates)
        or not same
        and (
            owner
            or owned
            or u == "@speaker"
            or x == "@speaker"
            or v == "@speaker"
            or y == "@speaker"
        )
    )
    score = 0
    if actor or obj:
        score = (
            1
            + int(actor)
            + int(obj)
            + 0.5 * int(bool(set(mods) & set(attrs)))
            + 0.5 * int(bool(set(days) & set(dates)))
        )
    full = bool(
        actor
        and obj
        and not conflict
        and not risk
        and set(mods) <= set(attrs)
        and set(days) <= set(dates)
    )
    return score, conflict, full


def frame_score(query, source, same):
    pairs = [
        compare(a, b, same) for a in query for b in source if a[1] == b[1] and a[1]
    ]
    if not pairs:
        return 0, 0, False, False
    return (
        max(p[0] for p in pairs),
        max((p[0] for p in pairs if not p[1]), default=0),
        all(p[1] for p in pairs),
        any(p[2] for p in pairs),
    )


def vocabulary(raw):
    return {w for w in raw if w not in STOP and len(w) > 2}


def order(scores):
    turns = {}
    for (t, j), score in scores.items():
        if t not in turns or (score, -j) > turns[t]:
            turns[t] = (score, -j)
    return [
        [t, -j]
        for t, (_, j) in sorted(turns.items(), key=lambda item: (-item[1][0], item[0]))
    ]


def rank(material, queries, parsed, frames, speakers=None, retain=3):
    """Use one turn per rank. The uniqueness gate counts distinct assertions before top-k."""
    bank = {int(k[1:]): v for k, v in material.items()}
    lexical = index(bank, {w for q in queries for w in keywords(q)})
    terms = {}
    frequencies = Counter()
    for t, rows in bank.items():
        found = set()
        for j, row in enumerate(rows):
            ws = vocabulary(parsed[row[2]][0])
            terms[t, j] = ws
            found.update(ws)
        frequencies.update(found)
    weights = {
        w: math.log((len(bank) + 1) / (count + 0.5)) for w, count in frequencies.items()
    }
    result = {m: [] for m in METHODS}
    checks = []
    for query in queries:
        words, roles = parsed[query]
        wanted = vocabulary(words)
        raw = match(lexical, query)
        result["lexical"].append([r[:2] for r in raw[:retain]])
        lemma = {}
        joint = {}
        guarded = {}
        eligible = []
        for addr, ws in terms.items():
            shared = ws & wanted
            bonus, safe, veto, full = frame_score(
                roles, frames.get(addr, ()), speakers is None or speakers[addr[0]]
            )
            if len(shared) < 2 and not bonus:
                continue
            score = sum(weights[w] for w in sorted(shared)) / math.sqrt(8 + len(ws))
            if len(shared) >= 2:
                lemma[addr] = score
            joint[addr] = score + bonus
            if not veto and (safe or len(shared) >= 2):
                guarded[addr] = score + safe
            if full:
                assert not veto and safe and addr in guarded
                eligible.append(list(addr))
        for m, scores in (("lemma", lemma), ("roles", joint), ("cautious", guarded)):
            result[m].append(order(scores)[:retain])
        approved = eligible if len(eligible) == 1 else []
        result["unique"].append(approved)
        checks.append([len(eligible), len(approved)])
    return result, checks


def local_frames(material, parsed):
    return {
        (int(k[1:]), j): parsed[r[2]][1]
        for k, rows in material.items()
        for j, r in enumerate(rows)
    }
