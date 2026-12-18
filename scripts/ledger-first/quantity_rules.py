"""Evidence classification and matching. No benchmark questions or labels at ingestion."""

import re

from quantity_ingest import LEFT, NUMBER

FAMILY = {"D": "activity", "L": "delay", "R": "delay", "B": "gap", "G": "gap"}
STOP = re.compile(
    r"\b(if|might|would|not|never|didn't|wasn't|may|could|perhaps|approximately|around|roughly|almost|about|possibly|estimated|up to|will|plan to|planning to|aim to|expected to|intend to|at least|more than|less than)\b",
    re.IGNORECASE,
)
BOUNDARY = re.compile(r"(?<=[.?!;])\s+|\n| ->-> ")
NOUN = r"(?:the )?[a-z][a-z'-]*(?: [a-z][a-z'-]*){0,4}"
EVENT = r"(?:happened|started|occurred|came|was held|arrived|ended|began|finished)"


def classify_source(text, row):
    a = row["offset"]
    b = a + len(row["literal"])
    assert text[a:b] == row["literal"]
    left = BOUNDARY.split(text[:a])[-1]
    right = BOUNDARY.split(text[b:])[0]
    snippet = text[max(0, a - min(len(left), 65)) : b + min(len(right), 65)]
    unsupported = ("U", "", "", snippet)
    if (
        not row["days"]
        or STOP.search(left[-90:])
        or re.search(
            r"\b(correction|actually meant|i was wrong)\b", text, re.IGNORECASE
        )
        or re.search(r"^\s*(?:or|to)\b", right, re.IGNORECASE)
    ):
        return unsupported
    r = right.rstrip(" .?!;").lower()
    l = left.lower()
    hit = LEFT.search(left)
    cue = hit[0].strip().removesuffix(" exactly").lower() if hit else ""
    if cue in {
        "delayed",
        "delayed by",
        "delay of",
        "postponed by",
        "pushed back by",
        "late by",
    } or re.match(r" (?:late|behind schedule|delay)\b", r):
        code = "L"
    elif cue == "moved up by" or re.match(r" (?:early|ahead of schedule)\b", r):
        code = "R"
    elif re.match(r" (?:after|before) \w", r) and re.search(r"\b" + EVENT + r" $", l):
        code = "G" if r.startswith(" after ") else "B"
    elif cue in {
        "ran for",
        "continued for",
        "worked for",
        "was active for",
        "took",
        "lasted",
        "went on for",
        "spent",
        "duration of",
    }:
        code = "D"
    else:
        return unsupported
    # Tight syntax binds endpoints. Other supported cues are advisory only.
    if len(list(NUMBER.finditer(left + row["literal"] + right))) != 1:
        return unsupported
    if code in ("B", "G"):
        m = re.fullmatch(r"(" + NOUN + r") " + EVENT + r" ", l)
        n = re.fullmatch(r" (?:after|before) (" + NOUN + r")", r)
        if m and n:
            u, v = normalize(m[1]), normalize(n[1])
            if u and v and u != v:
                return (code, v, u, snippet) if code == "G" else (code, u, v, snippet)
    elif code == "D":
        m = re.fullmatch(
            r"("
            + NOUN
            + r") (?:ran for|continued for|worked for|was active for|took|lasted|went on for) ",
            l,
        )
        name = normalize(m[1]) if m and not r else ""
        if l == "i worked for " and re.fullmatch(" on " + NOUN, r):
            name = normalize(r[4:])
        if name:
            return code, name + "/start", name + "/finish", snippet
    else:
        m = re.fullmatch(
            r"("
            + NOUN
            + r") (?:was delayed by|was postponed by|was|finished|arrived) ",
            l,
        )
        name = (
            normalize(m[1])
            if m
            and r in ("", " late", " early", " ahead of schedule", " behind schedule")
            else ""
        )
        if name:
            return code, name + "/planned", name + "/actual", snippet
    return code, "", "", snippet


def normalize(noun):
    name = noun.strip().removeprefix("the ")
    if name in ("he", "it", "this", "she", "we", "they", "i", "that", "you"):
        return ""
    return name


def ask(question):
    q = question.lower().rstrip("? .")
    if m := re.fullmatch(
        r"how (?:many days|long) (?:passed )?between ("
        + NOUN
        + r") and ("
        + NOUN
        + r")",
        q,
    ):
        return "gap", normalize(m[1]), normalize(m[2])
    if m := re.fullmatch(
        r"how many days after ("
        + NOUN
        + r") did ("
        + NOUN
        + r") (?:start|finish|happen|occur|arrive)",
        q,
    ):
        return "gap", normalize(m[1]), normalize(m[2])
    if m := re.fullmatch(r"how long did (" + NOUN + r") (?:last|take)", q):
        name = normalize(m[1])
        if name:
            return "activity", name + "/start", name + "/finish"
    if m := re.fullmatch(r"how (?:many days late|late) was (" + NOUN + r")", q):
        name = normalize(m[1])
        if name:
            return "delay", name + "/planned", name + "/actual"
    if re.search(
        r"\bbetween\b|how (?:many \w+|long) (?:passed )?(?:before|after)\b", q
    ):
        return "gap", "", ""
    if re.search(r"\b(?:late|delayed by|ahead of schedule|behind schedule)\b", q):
        return "delay", "", ""
    if re.search(r"\b(?:last|take|duration|spent)\b", q):
        return "activity", "", ""
    return "unknown", "", ""


def decide(x):
    role = x["vote"]
    if not (
        role in FAMILY
        and role == x["sourceRole"]
        and x["scope"]
        and x["turn"] > 0
        and 0 < x["days"] <= 6993
    ):
        return [None, None]
    value = x["days"] * (-1 if role == "R" else 1)
    match = (
        x["origin"]
        and x["target"]
        and x["origin"] != x["target"]
        and x["first"] == x["origin"]
        and x["last"] == x["target"]
        and x["requested"] == FAMILY[role]
        and x["scope"] == x["queryScope"]
        and x["turn"] <= x["asOf"]
    )
    return [value, value if match else None]
