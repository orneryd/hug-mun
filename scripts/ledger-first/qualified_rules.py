"""Question-independent local assertions and a conservative date witness gate."""

import re
from datetime import date

from fact_times import DUE, OCCURRED, SCHEDULED
from neighbor_trial import proof

# Intentionally narrow. Preserve the order of nouns, numbers and ordinal words.
PAST = r"(?:[a-z]{3,}ed|bought|met|sent|took|made|won|saw|paid|gave|got|had|wrote|built|began|held)"
SUBJECT = r"(?:i|we|my [a-z]+|our [a-z]+|[a-z]+)"
UNSAFE = r"\b(?:said|says|reported|heard|according|quoted|reportedly|repeating|possibly|maybe|might|could|should|would|unsure|not|never|if|unless|or|whether|cancel\w*|incorrect|withdrawn|mistaken|actually|wrong|think|believe|before|after|other|instead|tentative\w*|revised|rescheduled)\b|n't\b"
PENDING = r"(?:pending|subject to|contingent on|provided that|if|unless)"
LOOSE = r"\b(?:it|him|her|he|she|they|them|that|this|those|someone|something|there)\b"
SKIP = {
    "a",
    "an",
    "the",
    "pretty",
    "just",
    "already",
    "finally",
    "recently",
    "personally",
}


def clean(t):
    return " ".join(
        t.lower().replace("’", "'").replace("'s", " s").replace("-", " ").split()
    )


def core(t):
    return " ".join(w for w in t.split() if w not in SKIP)


def parse(text, query=False):
    """Return (role, actor/action/object key, unresolved qualification)."""
    t = clean(text)
    unknown = (0, "", "")
    if query:
        t = re.sub(r"^when ", "", t)
        if re.search(UNSAFE, t):
            return unknown
        # An infinitive of purpose is not a second action or the subject.
        t = re.split(r" to (?:avoid|prevent|discuss|prepare|ensure) ", t)[0]
        t = re.sub(r" date$", "", t)
    else:
        if text.split().count("TARGET") != 1:
            return unknown
        pre, post = map(clean, text.split("TARGET"))
        pre = re.sub(r"\b(dr|ms|mr|mrs|prof) \.", r"\1", pre)
        pre = re.split(r"[.!?;]", pre)[-1].strip()
        post = re.split(r"[.!;]", post)[0].strip()
        if re.search(
            r"\b(?:cancel\w*|withdrawn|wrong|incorrect|instead|mistaken|or|revised)\b",
            post,
        ):
            return unknown
        suffix = re.match(rf"^,? *({PENDING}) (.+)", post)
        if suffix and re.search(
            r"\b(?:scheduled|planned|planning|booked|reserved)\b", pre
        ):
            condition = re.split(r"[,?]", suffix[2])[0].strip()
            if not condition or re.search(r"\b(?:other|target)\b", condition):
                return unknown
            phrase = suffix[1] + " " + condition
            # Keep tentative evidence even for an indirect or subordinate plan.
            event = re.search(
                r"(?:scheduled|booked|reserved) (.{1,80}) for$|(.{1,80}) (?:scheduled|planned) for$",
                pre,
            )
            label = core(event[1] or event[2]) if event else ""
            if not label and pre.endswith(" starting"):
                label = core(pre[:-9])
            if not label or re.search(
                r"\b(?:never|not|would|might|cancel\w*|other)\b|n't\b", label
            ):
                return unknown
            if re.search(
                r"\b(?:never|not|would|might|cancel\w*)\b|n't\b", pre.split(" , ")[-1]
            ):
                return unknown
            return SCHEDULED, label, phrase
        if re.search(rf"\b{PENDING}\b", post) or re.search(UNSAFE, pre):
            return unknown
        if "?" in post and not re.search(
            r", (?:what|when|should|is|do|how|was|can|will|are)\b", post
        ):
            return unknown
        # Drop an appositive title and name only between commas.
        pre = re.sub(
            r"^(my [a-z]+|our [a-z]+) , (?:dr|ms|mr|mrs|prof) [a-z]+(?: [a-z]+){0,2} , ",
            r"\1 ",
            pre,
        )
        pre = re.split(r" , (?:so|and|but) ", pre)[-1]
        if re.match(
            r"^(?:did|has|do|have|why|when|where|what|how|is|was|will|can|who|does|are|had)\b",
            pre,
        ):
            return unknown
        if pre.endswith(" on") and re.search(r"\bneed to\b", pre):
            return unknown
        if (
            pre.endswith(" by")
            and re.search(r"\bneed to \w+", pre)
            or pre.endswith(" on")
        ):
            t = pre[:-3]
        elif pre.endswith(" for") and "scheduled" in pre:
            t = pre[:-4]
        else:
            return unknown
    if re.search(LOOSE, t) or not re.fullmatch(r"[a-z0-9' ]+", t):
        return unknown
    if re.search(
        r"\b(?:had|have|has) (?:planned|intended|expected|wanted|hoped|scheduled|proposed)\b",
        t,
    ):
        return unknown
    duty = re.fullmatch(r"(i|we) need to ([a-z]+) (.+)", t)
    if duty:
        return DUE, duty[1] + " " + duty[2] + " " + core(duty[3]), ""
    booked = re.fullmatch(
        r"(?:i have (.+) scheduled|i've scheduled (.+)|my (.+) is scheduled)", t
    )
    if booked:
        return SCHEDULED, "my " + core(next(x for x in booked.groups() if x)), ""
    past = re.fullmatch(
        rf"({SUBJECT}) (?:(?:just|already|finally|recently|personally) )?({PAST}) (.+)",
        t,
    )
    if past and past[2] not in {
        "scheduled",
        "planned",
        "wanted",
        "hoped",
        "intended",
        "expected",
        "decided",
        "considered",
        "tried",
        "asked",
    }:
        obj = core(past[3])
        if (
            len(obj.split()) >= 2
            and not re.search(r"\b(?:to|if|because|while|since|by|on)\b", obj)
            and not re.search(rf" and {PAST}\b", obj)
        ):
            return OCCURRED, past[1] + " " + past[2] + " " + obj, ""
    if query and re.fullmatch(r"my [a-z0-9 ]+", t) and not re.search(rf"\b{PAST}\b", t):
        return SCHEDULED, core(t), ""
    return unknown


def mention(scope, turn, month, day, year, ws):
    t = " ".join(ws)
    role, key, condition = parse(t)
    # A title may match a question but distinct named people cannot share a year.
    clause = re.split(
        r"[!?;.] ",
        re.sub(r"\b(dr|ms|mr|mrs|prof) \.", r"\1", clean(t.partition("TARGET")[0])),
    )[-1]
    named = re.match(r"^(?:my|our) [a-z]+ , ((?:dr|ms|mr|mrs|prof) [a-z ]+) , ", clause)
    if key and named:
        key += "|" + named[1]
    # A different follow-up question is not independent wording.
    clause = re.split(r" , (?:so|and|but) ", clause)[-1]
    try:
        date(year or 2000, month, day)
        code = 100 * month + day
    except ValueError:
        code = year = 0
    return {
        "event": scope + "/" + key if key else "",
        "role": role,
        "day": code,
        "year": year,
        "turn": turn,
        "wording": " ".join(re.findall(r"\w+", clause)),
        "condition": condition,
    }


def matches(m, scope, request):
    role, key, _ = request
    if not key or role != m["role"]:
        return False
    return m["event"].partition("|")[0] == scope + "/" + key or (
        role == OCCURRED and m["event"].startswith(scope + "/" + key + " for ")
    )


def eligible(s, d, cut):
    return bool(
        s["event"]
        and s["event"] == d["event"]
        and s["role"] == d["role"]
        and s["day"]
        and s["day"] == d["day"]
        and not (s["condition"] or d["condition"])
        and max(s["turn"], d["turn"]) <= cut
        and s["turn"] != d["turn"]
        and s["wording"] != d["wording"]
        and d["year"] > 0
    )


def decide(c):
    s = c["source"]
    donors = [d for d in c["candidates"] if eligible(s, d, c["cut"])]
    years = {d["year"] for d in donors}
    y = s["year"] or (next(iter(years)) if c["years"] and len(years) == 1 else 0)
    visible = bool(s["event"] and s["turn"] <= c["cut"])
    keep = bool(visible and c["plans"] and s["condition"] and s["role"] == SCHEDULED)
    positive = bool(
        visible and not s["condition"] and 1 <= s["role"] <= 5 and s["day"] and y
    )
    return [y, keep, positive, len(donors)]


def verify_gate(rows):
    for i in range(0, len(rows), 400):
        part = rows[i : i + 400]
        assert proof("Qualified", part) == [decide(c) for c in part]
    print(len(rows), "date and schedule decisions matched Lean", flush=True)
