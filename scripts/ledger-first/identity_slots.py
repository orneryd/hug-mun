"""Date-blind dependency features for provisional event links."""

import json
from collections import Counter, defaultdict
from math import log
from typing import NamedTuple

from fields_ingest import stem
from reader import load

IGNORE = {
    "time",
    "date",
    "day",
    "week",
    "month",
    "year",
    "hour",
    "minute",
    "number",
    "difference",
    "gap",
    "amount",
    "many",
    "long",
    "much",
    "today",
    "yesterday",
    "tomorrow",
}
GENERIC = {
    "do",
    "be",
    "have",
    "want",
    "need",
    "ask",
    "tell",
    "say",
    "think",
    "know",
    "wonder",
    "help",
    "give",
    "get",
    "make",
    "let",
    "try",
}
ACTIONS = {
    "begin": "start",
    "launch": "start",
    "finish": "complete",
    "end": "complete",
    "completion": "complete",
    "arrival": "arrive",
    "departure": "depart",
    "submission": "submit",
    "payment": "pay",
    "purchase": "buy",
    "meeting": "meet",
    "attendance": "attend",
    "registration": "register",
}
VEHICLE = {"car", "vehicle", "van", "hatchback", "truck", "compact", "sedan", "suv"}


class Frame(NamedTuple):
    actor: str
    action: str
    objects: tuple
    negative: bool
    subject: str


def frames(doc):
    children = defaultdict(list)
    for i, h, *_ in doc:
        if i != h:
            children[h].append(i)
    verbs = {t[0] for t in doc if t[3] == "VERB" and t[4] not in GENERIC}

    # A calendar phrase can attach to a noun or a predicate. Prefer its governing verb.
    def governing(i):
        seen = set()
        while i not in seen:
            if i in verbs:
                return i
            seen.add(i)
            i = doc[i][1]
        return None

    owners = [governing(t[0]) for t in doc]
    dated = {owners[t[0]] for t in doc if t[5] == "date"} - {None}
    output = []
    for i in sorted(dated or verbs or {-1}):
        subject = []
        negative = False
        if i >= 0:
            subject = [j for j in children[i] if doc[j][2] == "nsubj"]
            for j in children[i]:
                if doc[j][2] == "agent":
                    subject.extend(k for k in children[j] if doc[k][2] == "pobj")
            negative = any(doc[j][2] == "neg" for j in children[i])
        who = ""
        actor = ""
        if len(subject) == 1:
            subj = doc[subject[0]]
            who = subj[4]
            if who == "i" or subj[3] == "PROPN":
                actor = who
        objects = set()
        for j, _, dep, pos, lemma, _, stop in doc:
            if owners[j] not in (i, None) or j in subject or stop or lemma in IGNORE:
                continue
            if pos in ("NOUN", "PROPN", "ADJ", "NUM") and dep not in (
                "npadvmod",
                "poss",
            ):
                objects.add(stem(lemma))
        word = doc[i][4] if i >= 0 else ""
        action = stem(ACTIONS.get(word, word)) if word else ""
        output.append(Frame(actor, action, tuple(sorted(objects)), negative, who))
    return output


def read(lab):
    with (lab / "doc.jsonl").open() as f:
        return {
            k: frames(json.loads(row))
            for k, row in zip(load(lab / "masked.json"), f, strict=True)
        }


class Link(NamedTuple):
    score: int
    actor: bool
    action: bool
    obj: bool
    conflict: bool
    negative: bool


def support(link, strict=False):
    return (
        link.action
        and link.obj
        and not (link.conflict or link.negative)
        and (link.actor or not strict)
    )


def weights(bank):
    counts = Counter(w for group in bank for w in {w for x in group for w in x.objects})
    return {
        w: round(100 * log(1 + (len(bank) + 1) / (n + 1))) for w, n in counts.items()
    }


def compare(query, source, idf):
    links = []
    for q in query:
        for x in source:
            actor = bool(q.actor and q.actor == x.actor)
            action = bool(q.action and q.action == x.action)
            overlap = sorted(set(q.objects) & set(x.objects))
            conflict = bool(q.actor and x.actor and q.actor != x.actor)
            negative = q.negative or x.negative
            score = (
                0
                if conflict or negative or not (action or overlap)
                else (
                    sum(idf[w] for w in overlap)
                    + 150 * action
                    + 30 * actor
                    + 100 * (action and bool(overlap))
                )
            )
            links.append(Link(score, actor, action, bool(overlap), conflict, negative))
    return max(links)


def choose(links, strict=False):
    seq = [
        i for i, x in enumerate(links) if x.score and (not strict or support(x, True))
    ]
    return max(seq, key=lambda i: links[i].score) if seq else None


def motion(group):
    # Vehicle as grammatical subject, not an object of a witness's verb.
    return any(
        not x.negative
        and x.subject in VEHICLE
        and (
            x.action in (stem("weave"), stem("drift"))
            or x.action in (stem("go"), stem("cross"))
            and stem("line") in x.objects
        )
        for x in group
    )
