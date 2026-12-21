"""Bounded, local evidence signals. No access to annotations or claim state."""

import re
from typing import NamedTuple

TOKEN = re.compile(r"[a-z]+|\d+(?:[.:]\d+)?")
STOP = {
    "a",
    "an",
    "the",
    "i",
    "my",
    "me",
    "mine",
    "you",
    "yours",
    "your",
    "we",
    "us",
    "our",
    "ours",
    "he",
    "she",
    "his",
    "him",
    "her",
    "they",
    "them",
    "their",
    "there",
    "it",
    "its",
    "this",
    "that",
    "these",
    "those",
    "am",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "have",
    "has",
    "had",
    "do",
    "did",
    "does",
    "can",
    "could",
    "will",
    "would",
    "should",
    "shall",
    "might",
    "may",
    "of",
    "for",
    "to",
    "up",
    "at",
    "on",
    "in",
    "or",
    "and",
    "with",
    "from",
    "by",
    "as",
    "if",
    "so",
    "but",
    "about",
    "how",
    "what",
    "which",
    "where",
    "when",
    "who",
    "whom",
    "why",
    "many",
    "much",
    "long",
    "any",
    "all",
    "first",
    "last",
    "please",
    "tell",
    "answer",
    "question",
    "according",
    "conversation",
    "user",
    "assistant",
    "said",
    "say",
    "mentioned",
    "no",
    "yes",
}
TIME = {
    "yesterday",
    "now",
    "tomorrow",
    "today",
    "morning",
    "afternoon",
    "evening",
    "midnight",
    "am",
    "pm",
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}
GROUPS = {
    "time": {
        "when",
        "time",
        "day",
        "days",
        "week",
        "weeks",
        "month",
        "months",
        "year",
        "years",
        "date",
        "dates",
        "before",
        "after",
        "earlier",
        "later",
        "during",
        "order",
        "long",
    },
    "quantity": {
        "many",
        "much",
        "number",
        "total",
        "amount",
        "cost",
        "price",
        "count",
        "often",
        "times",
    },
    "outcome": {
        "happened",
        "outcome",
        "result",
        "status",
        "did",
        "completed",
        "finish",
        "finished",
        "successful",
        "success",
        "failed",
    },
    "revision": {
        "change",
        "changed",
        "corrected",
        "correction",
        "revised",
        "updated",
        "actually",
        "instead",
        "rescheduled",
    },
    "uncertain": {
        "sure",
        "uncertain",
        "unknown",
        "confirmed",
        "possible",
        "unclear",
        "know",
    },
}
OUT = {
    "succeeded",
    "failed",
    "finished",
    "completed",
    "fixed",
    "repaired",
    "canceled",
    "cancelled",
    "declined",
    "approved",
    "rejected",
    "won",
    "lost",
    "returned",
}
REV = {
    "correction",
    "corrected",
    "actually",
    "instead",
    "revised",
    "rescheduled",
    "postponed",
}
HEDGE = {
    "maybe",
    "possibly",
    "perhaps",
    "probably",
    "unsure",
    "uncertain",
    "unknown",
    "unclear",
    "apparently",
    "reportedly",
}
POLAR = re.compile(r"^\s*(?:yes|no|yep|nope)\b")
UNSURE = re.compile(
    r"\b(?:not sure|no idea|don['’]t know|cannot confirm|can['’]t confirm|no longer|no problem|no worries)\b"
)


class Features(NamedTuple):
    words: set
    details: set
    asks: bool
    direct: bool
    qualified: bool


def features(text):
    text = text.lower()
    words = set(TOKEN.findall(text))
    nums = {w for w in words if w[0].isdigit()}
    details = {("quantity", w) for w in nums}
    details.update(
        ("time", w)
        for w in (words & TIME) | {n for n in nums if ":" in n or len(n) == 4}
    )
    details.update(("outcome", w) for w in words & OUT)
    details.update(("revision", w) for w in words & REV)
    qualified = bool(words & HEDGE or UNSURE.search(text))
    if qualified:
        details.add(("uncertain", "hedged"))
    return Features(
        words - STOP, details, "?" in text, bool(POLAR.match(text)), qualified
    )


def request(text):
    words = set(TOKEN.findall(text.lower()))
    return words - STOP, {k for k, v in GROUPS.items() if words & v}


class Points(NamedTuple):
    terms: int
    detail: bool
    direct: bool

    def total(self):
        return self.terms + 2 * int(self.detail) + 2 * int(self.direct)


def contribution(q, parent, reply):
    words, wants = q
    matched = words & reply.words
    contact = bool(matched or (parent and words & parent.words))
    unique = matched - parent.words if parent else matched
    detail = contact and any(
        kind in wants and (not parent or (kind, w) not in parent.details)
        for kind, w in reply.details
    )
    direct = (
        contact
        and reply.direct
        and not reply.qualified
        and (parent is None or parent.asks)
    )
    return Points(min(3, len(unique)), detail, direct)
