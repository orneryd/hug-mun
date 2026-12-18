"""Shared extraction contract. No generated words, anonymous pronoun aliases or date propagation."""

import re
from collections import Counter
from datetime import date

from fields_ingest import UNSAFE, calendar_fields, stem
from frame_infer import tokens
from reader import digest
from subject_index import BLOCK, action

ROLES = ("items", "others", "places", "dates")
FIELDS = ("scope", "subject", "verb", "status", *ROLES, "numbers")
SKIP = {
    "the",
    "a",
    "an",
    "in",
    "at",
    "on",
    "from",
    "by",
    "my",
    "to",
    "of",
    "our",
    "his",
    "her",
    "its",
    "their",
    "with",
    "as",
    "and",
    "for",
    "during",
    "that",
    "was",
    "is",
    "are",
    "be",
    "were",
    "when",
    "did",
    "have",
    "had",
    "has",
    "just",
    "already",
    "also",
    "finally",
    "then",
    "into",
    "ve",
    "ll",
    "s",
    "before",
    "after",
}
BAD_VERBS = {
    "do",
    "did",
    "doing",
    "have",
    "has",
    "had",
    "be",
    "am",
    "are",
    "is",
    "was",
    "were",
    "when",
    "how",
    "what",
    "where",
    "who",
    "which",
    "will",
    "would",
    "should",
    "could",
    "might",
    "can",
    "may",
    "must",
    "not",
}
PLAN = re.compile(
    r"\b(?:will|intend(?:ed)?|plan(?:ned)?|hope(?:d)?|going|aim(?:ed)?|want(?:ed)?|expect(?:ed)?|scheduled)\b",
    re.IGNORECASE,
)
FRAME = re.compile(r"[DPCNU](?:\|\d+){2}(?:\|\d+(?:,\d+){0,9}){4}")


def normalized(word):
    return word if word[0].isdigit() else stem(word.casefold())


def positions(code, words):
    if not FRAME.fullmatch(code):
        return None
    status, *groups = code.split("|")
    used = set()
    fields = []
    for group in groups:
        indexes = [] if group == "0" else list(map(int, group.split(",")))
        for i in indexes:
            if i in used or not 1 <= i <= len(words):
                return None
            used.add(i)
        fields.append(indexes)
    return status, fields


def frame(scope, text, code, *, source=None):
    """Bind the caller only for an explicit first-person subject in this study."""
    words = tokens(text)
    decoded = positions(code, words)
    if decoded is None:
        return None, "malformed"
    status, (subjects, verbs, *groups) = decoded
    if status not in ("D", "P") or UNSAFE.search(text.replace("’", "'")):
        return None, "unsafe"
    if not scope or not subjects or words[subjects[0] - 1].casefold() != "i":
        return None, "unbound"
    if not verbs or verbs[0] <= subjects[0]:
        return None, "predicate"
    predicate = words[verbs[0] - 1].casefold()
    if not predicate.isalpha() or predicate in BAD_VERBS | BLOCK:
        return None, "predicate"
    if bool(PLAN.search(text)) != (status == "P"):
        return None, "status"
    if source is not None:
        if (
            source["scope"] != scope
            or source["actor"] != "i"
            or source["method"] != "direct"
        ):
            return None, "unanchored"
        if not source["safe"] or source["action"] != stem(predicate):
            return None, "action_disagreement"
        if (status == "D" and (not source["occurred"] or source["planned"])) or (
            status == "P" and not source["planned"]
        ):
            return None, "status_disagreement"
    row = {
        "scope": scope,
        "subject": digest([scope, "narrator"]),
        "verb": action(predicate),
        "status": status,
    }
    covered = set(subjects + verbs)
    for key, indices in zip(ROLES, groups, strict=True):
        terms = set()
        for j in indices:
            w = words[j - 1].casefold()
            if w not in SKIP and w not in BLOCK:
                terms.add(normalized(w))
        row[key] = sorted(terms)
        covered.update(indices)
    row["numbers"] = sorted({w for w in words if w[0].isdigit()})
    row["complete"] = all(
        i in covered or w.casefold() in SKIP or (status == "P" and PLAN.fullmatch(w))
        for i, w in enumerate(words, 1)
    )
    row["dated"] = 0
    if source is not None and source["ordinal"] and status == "D":
        timed = " ".join(words[j - 1] for j in groups[-1])
        fields = calendar_fields(timed)
        if fields["precision"] == "full":
            value = date(fields["year"], fields["month"], fields["day"]).toordinal()
            if source["ordinal"] == value:
                row["dated"] = value
    return row, "ok"


def specific(row):
    return row["complete"] and any(row[k] for k in ROLES)


def fits(q, x, strict):
    return all(q[k] == x[k] for k in FIELDS[:4]) and (
        not strict or (specific(q) and all(set(q[k]) <= set(x[k]) for k in FIELDS[4:]))
    )


def unique(q, candidates, strict):
    turns = {x["turn"] for x in candidates if fits(q, x, strict)}
    return next(iter(turns)) if len(turns) == 1 else 0


def prioritize(ranks, turn):
    if not turn or turn not in ranks:
        return ranks
    return [turn] + [v for v in ranks if v != turn]


class Store:
    def __init__(self, db):
        self.db = db
        self.records = {}
        db.run(
            "CREATE CONSTRAINT mention_key FOR (e:FrameReading) REQUIRE e.uid IS NODE KEY"
        )
        db.run(
            "CREATE INDEX frame_lookup FOR (e:FrameReading) ON (e.subject,e.verb,e.status)"
        )

    def put(self, rows):
        if not rows:
            return
        self.db.run(
            """UNWIND $rows AS x CREATE (:FrameReading {
            uid:x.uid,scope:x.scope,subject:x.subject,verb:x.verb,status:x.status,
            items:x.items,others:x.others,places:x.places,dates:x.dates,numbers:x.numbers,
            turn:x.turn,dated:x.dated})""",
            {"rows": rows},
        )
        for x in rows:
            assert x["uid"] not in self.records
            self.records[x["uid"]] = x

    def find(self, q, ranked, strict):
        if not ranked or (strict and not specific(q)):
            return []
        query = """MATCH (e:FrameReading {subject:$subject,verb:$verb,status:$status})
        WHERE e.scope=$scope AND e.turn IN $ranked"""
        if strict:
            query += """
            AND ALL(v IN $items WHERE v IN e.items)
            AND ALL(v IN $others WHERE v IN e.others)
            AND ALL(v IN $places WHERE v IN e.places)
            AND ALL(v IN $dates WHERE v IN e.dates)
            AND ALL(v IN $numbers WHERE v IN e.numbers)"""
        result = self.db.run(
            query + " RETURN e.uid,e.turn,e.dated", q | {"ranked": ranked}
        )
        rows = []
        for key, t, dated in result:
            x = self.records[key]
            assert x["turn"] == t and x["dated"] == dated
            rows.append(x)
        expected = [
            x
            for x in self.records.values()
            if x["scope"] == q["scope"] and x["turn"] in ranked and fits(q, x, strict)
        ]
        assert Counter(x["uid"] for x in expected) == Counter(x["uid"] for x in rows)
        return rows
