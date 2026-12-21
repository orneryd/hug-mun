"""Speaker hints may reorder a read, never bind a claim."""

import re
from collections import Counter

from cursor import wire
from review import required

ARMS = ("neutral", "reports", "replies", "speaker", "episode", "joint")
DEPTH = 128
LIMIT = 32000
EXTRA = ("broad", "selective", "limited")
SPEECH = r"(?:say|said|says|tell|told|ask(?:ed)?|mention(?:ed)?|describ(?:e|ed)|suggest(?:ed)?|recommend(?:ed)?|advise[ds]?|provid(?:e|ed)|explain(?:ed)?|writ(?:e|ten)|wrote|report(?:ed)?|confirm(?:ed)?|not(?:e|ed)|shar(?:e|ed)|repl(?:y|ied)|answer(?:ed)?|propos(?:e|ed)|giv(?:e|en)|gave|list(?:ed)?|stat(?:e|ed)|recall(?:ed)?|call(?:ed)?)"
MOD = r"(?:(?:have|had|did|do|previously|first|last|earlier|originally|ever|already|just|also|initially|recently) ){0,3}"
SOURCE = r"(?:answer|advice|response|reply|explanation|suggestion|recommendation|proposal|statement|account|report|description|message|request|question|comment|note)s?"
QUOTES = re.compile(r'“[^”]*”|"[^"]*"|‘[^’]*’')
USER = re.compile(
    r"\b(?:i "
    + MOD
    + SPEECH
    + "|my "
    + MOD
    + SOURCE
    + r"|(?:did|have|had|was|were|am|can) i|i (?:was|am|had|have|went|got|bought|used|made|took|started|finished|moved|did|chose|planned|visited|decided))\b"
)
ASSISTANT = re.compile(
    r"\b(?:you "
    + MOD
    + SPEECH
    + "|your "
    + MOD
    + SOURCE
    + r"|(?:answer|advice|reply|recommendations?) (?:from|by) you)\b"
)
COMMON = re.compile(r"\b(?:we|our|us|each other|both speakers)\b")


def preference(text):
    text = " ".join(QUOTES.sub(" ", text).lower().split())
    u, a = bool(USER.search(text)), bool(ASSISTANT.search(text))
    if u == a or COMMON.search(text):
        return None
    return "user" if u else "assistant"


def multipliers(records, episodes):
    votes = Counter(episodes[u] for u in records[:24])
    return {u: 1 + min(3, votes[episodes[u]]) for u in records}


def orders(records, rows, fees, episodes, cue):
    # Freeze the unread exchange rank for the entire cursor.
    remaining = [u for u in records if rows[u]]
    value = {
        k: 1 / (25 + i) / fees[k] for i, u in enumerate(remaining) for k in rows[u]
    }
    owners = {k: u for u in remaining for k in rows[u]}
    boost = multipliers(records, episodes)
    # Stable tie break in user-before-reply input order.
    for arm in ARMS:
        role = {
            "reports": "user",
            "replies": "assistant",
            "speaker": cue,
            "joint": cue,
        }.get(arm)
        if arm in ("speaker", "joint") and cue is None:
            yield arm, None
            continue

        def key(k, arm=arm, role=role):
            u = owners[k]
            w = 4 if role == ("user" if k == u else "assistant") else 1
            return -value[k] * w * (boost[u] if arm in ("episode", "joint") else 1)

        yield arm, sorted(value, key=key)


def stream(order, fees, groups, parents, base, count, limit=LIMIT):
    """First-fit whole groups on page one. Stream the remainder in stable order."""
    charges = {
        flag: len(wire(["disputed" if flag else "unverified", [], [], []]))
        for flag in (False, True)
    }
    touched = bool(required(base, parents, groups))
    seen = set(base)
    order = list(order)
    pages = []
    spent = []
    while len(pages) < count:
        page = len(pages)
        if not order:
            break
        left = limit - charges[touched]
        more = []
        skipped = []
        for i, k in enumerate(order):
            if k in seen:
                continue
            group = groups.get(parents.get(k, k), ())
            if group:
                add = [k] + [x for x in group if x not in seen and x != k]
                amount = sum(fees[x] for x in add) + charges[True] - charges[touched]
            else:
                add = [k]
                amount = fees[k]
            if amount > left:
                if page == 0:
                    skipped.append(k)
                    continue
                if not more:
                    # All earlier positions, if any, have already been delivered.
                    touched = touched or bool(group)
                    payload = sum(fees[x] for x in add)
                    capacity = limit - len(wire(["buffering", [], [], []]))
                    last = limit - charges[touched]
                    assert capacity > 0
                    while payload > last:
                        take = min(capacity, payload - 1)
                        pages.append([])
                        spent.append(limit - capacity + take)
                        payload -= take
                        if len(pages) == count:
                            return pages, spent
                    left = last - payload
                    more.extend(add)
                    seen.update(add)
                    skipped = order[i + 1 :]
                else:
                    skipped = order[i:]
                break
            left -= amount
            seen.update(add)
            more.extend(add)
            touched = touched or bool(group)
            if left == 0:
                skipped += order[i + 1 :]
                break
        if not more:
            if any(k not in seen for k in order):
                raise ValueError("oversized obligation")
            break
        pages.append(more)
        spent.append(limit - left)
        order = skipped
    return pages, spent
