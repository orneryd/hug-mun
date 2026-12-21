"""Choose at most one reported action, then buy its missing linked source in full."""

import re
from collections import Counter
from typing import NamedTuple

from admission import content
from contribution import TIME, TOKEN, request
from cover import project, signals
from local_score import parts
from review import CUE

ARMS = (
    "words_all",
    "words_scope",
    "event_all",
    "focused",
    "direct",
    "guided_only",
    "small_focus",
)
LIGHT = {
    "tell",
    "list",
    "summarize",
    "explain",
    "describe",
    "provide",
    "show",
    "give",
    "remind",
    "know",
    "remember",
    "say",
    "mention",
    "ask",
    "share",
    "help",
    "think",
    "want",
    "like",
    "need",
    "do",
}
LOOSE = {
    "who",
    "whom",
    "what",
    "which",
    "that",
    "this",
    "it",
    "her",
    "him",
    "his",
    "he",
    "she",
    "they",
    "them",
    "their",
    "someone",
    "something",
    "anything",
    "me",
    "us",
    "you",
    "we",
}
DAY = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
PLAN = re.compile(
    r"\b(?:plan(?:ned|ning)?|intend(?:ed)?|schedule[d]?|expect(?:ed)?|will|would|might|going to|hope[d]?)\b",
    re.IGNORECASE,
)


class Action(NamedTuple):
    verb: str
    actor: str
    obj: str
    words: frozenset
    dates: frozenset
    flags: frozenset
    address: tuple


def role(text, span):
    if not span:
        return ""
    v = text[slice(*span)].casefold()
    return "" if v in LOOSE else v


def actions(key, text, parsed):
    for lo, hi, start, end, verb, actor, obj, flags in parsed:
        assert 0 <= lo <= start < end <= hi <= len(text)
        fragment = text[lo:hi]
        words = request(fragment)[0]
        dates = {
            v
            for v in TOKEN.findall(fragment.lower())
            if v in DAY or v in TIME or ":" in v or (len(v) == 4 and v.isdigit())
        }
        yield Action(
            verb.lower(),
            role(text, actor),
            role(text, obj),
            frozenset(words),
            frozenset(dates),
            frozenset(flags),
            (key, start, end),
        )


def bind(text, parsed, by_verb, visible):
    scores = {}
    family = set()
    for q in actions(None, text, parsed):
        if q.verb in LIGHT:
            continue
        for a in by_verb.get(q.verb, ()):
            key = a.address[0]
            if key not in visible:
                continue
            if q.actor and a.actor != q.actor:
                continue
            if q.obj and a.obj != q.obj:
                continue
            if q.dates and not q.dates <= a.dates:
                continue
            overlap = (q.words & a.words) - {q.verb}
            if not q.obj and not overlap:
                continue
            family.add(key)
            if ("negative_cue" in q.flags) != ("negative_cue" in a.flags):
                continue
            if "modal_cue" in a.flags and not PLAN.search(text):
                continue
            if (
                PLAN.search(text)
                and "modal_cue" not in a.flags
                and a.verb not in {"plan", "schedule", "expect"}
            ):
                continue
            score = (len(q.dates), int(bool(q.obj)) + int(bool(q.actor)), len(overlap))
            scores[a.address] = max(scores.get(a.address, ()), score)
    if not scores:
        return None, family, "unresolved"
    best = max(scores.values())
    top = [addr for addr, v in scores.items() if v == best]
    if len(top) != 1:
        return None, family, "tied"
    return top[0], family, "bound"


def substantive(text, parent):
    # Do not count a question or a verbatim echo as a new observation.
    seen = {content(p) for p in parts(parent)}
    return any(
        "?" not in p
        and not p.startswith((">", "“", '"'))
        and content(p) not in seen
        and TOKEN.search(p.lower())
        for p in parts(text)
    )


def evidence(q, docs, keys):
    return {k: signals(q, project(docs[k]["content"], q[0])) for k in keys}


def protect(fields, docs, movable, related):
    all_matches = set()
    scoped = set()
    for k in movable:
        terms, values = fields[k]
        if terms:
            all_matches.add(k)
        if values or k in related or CUE.search(docs[k]["content"]):
            scoped.add(k)
    return all_matches | scoped, scoped


def buy(old, movable, priority, fees, pins, free, cap, target, credit):
    if not credit or target is None or target in old or fees[target] > cap:
        return []
    room = free
    gone = []
    for k in sorted(movable - pins, key=lambda k: (priority[k], k)):
        if room >= fees[target]:
            break
        gone.append(k)
        room += fees[k]
    if room < fees[target]:
        return []
    return [target, *gone]


def compare(
    query, docs, old, movable, related, target, hits, fees, free, cap, rank, plain
):
    totals = Counter()
    if target is None or target in old:
        return {arm: [] for arm in ARMS}, totals
    q = request(query)
    fields = evidence(q, docs, old | {target})
    covered = set().union(*(fields[k][0] for k in old))
    fresh = bool(fields[target][0] - covered)
    every, scope = protect(fields, docs, movable, related)
    totals.update(
        missing=1,
        repeated=int(not fresh and bool(fields[target][0])),
        silent=int(not fields[target][0]),
        fresh=int(fresh),
        guided=int(target in hits),
        all_pins=len(every),
        scope_pins=len(scope),
    )
    results = {}
    for arm in ARMS:
        pins = every if arm.endswith("_all") else scope
        credit = (
            fresh if arm.startswith("words") else arm != "guided_only" or target in hits
        )
        limit = min(2000, cap) if arm == "small_focus" else cap
        result = buy(
            old,
            movable,
            plain if arm == "direct" else rank,
            fees,
            pins,
            free,
            limit,
            target,
            credit,
        )
        if result:
            added, *drop = result
            assert added == target and not set(drop) & pins and set(drop) <= movable
            assert fees[target] <= min(limit, free + sum(fees[k] for k in drop))
            totals.update(
                {
                    arm + "_accepted": 1,
                    arm + "_dropped": len(drop),
                    arm + "_zero": int(not fresh),
                    arm + "_repeat": int(not fresh and bool(fields[target][0])),
                }
            )
        results[arm] = result
    return results, totals
