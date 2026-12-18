"""Provisional time hints. No retrieval decision can update an event date."""

import math
import re
from dataclasses import dataclass

import numpy as np
from clauses import tokens
from clock_dates import STAMP
from resolve_graph import NOISE
from semantic_time import bonuses, mentioned

CUE = re.compile(
    r"\b(before|prior to|after|following|since|around|when|during|while|until)\b"
    r"(?:\s+the time (?:of|when))?\s+([^?.,!;]+)",
    re.IGNORECASE,
)
UNSAFE = re.compile(
    r"\b(if|might|could|would|should|will|maybe|hope\w*|planning|plans?|planned|"
    r"scheduled|intend\w*|expect\w*|cancel\w*|not|never|possible|tomorrow|"
    r"deadline|tentative|time anchor|reference date)\b|n['’]t\b|\?",
    re.IGNORECASE,
)
STOP = NOISE | {
    "our",
    "was",
    "his",
    "her",
    "order",
    "only",
    "items",
    "mention",
    "mentioned",
    "different",
    "list",
    "topics",
    "conversations",
    "conversation",
    "chat",
    "chats",
    "discussion",
    "discussions",
    "during",
    "how",
    "many",
    "much",
    "did",
    "has",
    "had",
    "been",
    "throughout",
    "period",
    "recent",
    "around",
    "before",
    "after",
    "following",
    "since",
    "prior",
    "while",
    "then",
    "until",
    "time",
    "when",
    "current",
    "last",
    "first",
    "latest",
    "each",
    "now",
    "various",
    "walk",
    "through",
    "brought",
    "sequence",
    "progress",
    "their",
    "home",
    "number",
    "count",
    "give",
    "tell",
    "there",
    "that",
    "these",
    "those",
    "please",
    "into",
    "about",
    "also",
    "more",
    "what",
    "which",
    "will",
    "should",
    "would",
    "help",
    "than",
    "earlier",
    "later",
    "next",
    "previous",
    "based",
    "originally",
}


def keywords(text):
    words = tokens(STAMP.sub(" ", text)) - STOP
    return {
        "move" if w in {"moving", "moved", "move"} else w
        for w in words
        if not w.isdigit()
    }


@dataclass(frozen=True)
class Report:
    day: int | None
    words: frozenset[str]
    safe: bool


def describe(text):
    day = mentioned(text)
    return Report(
        day,
        frozenset(keywords(text)) if day else frozenset(),
        bool(day and not UNSAFE.search(text)),
    )


def event_hint(question, reports):
    cues = list(CUE.finditer(question))
    if not cues or (cues[0].start() == 0 and cues[0][1].lower() == "when"):
        return "no_cue", None, 0
    if len(cues) != 1 or CUE.search(cues[0][2]):
        return "complex", None, 0
    cue, phrase = cues[0].groups()
    words = keywords(phrase)
    if not words:
        return "generic", None, 0
    matches = [i for i, r in enumerate(reports) if r.safe and words <= r.words]
    if not matches:
        return "unsupported", None, 0
    if len({reports[i].day for i in matches}) != 1:
        return "ambiguous", None, 0
    cue = cue.casefold()
    side = (
        -1
        if cue in {"before", "prior to", "until"}
        else 1
        if cue in {"after", "following", "since"}
        else 0
    )
    return "resolved", matches[0], side


def topic_hint(question, reports, order):
    words = keywords(question)
    return next((int(i) for i in order[:24] if words & reports[i].words), None)


def boost(reports, seed, side=0, *, positions=False):
    scores = np.zeros(len(reports))
    if seed is not None:
        anchor = reports[seed].day
        assert anchor is not None
        for i, r in enumerate(reports):
            if i == seed:
                continue
            if positions:
                scores[i] = bonuses(i, (seed, seed))[0]
            elif r.day and (not side or side * (r.day - anchor) > 0):
                scores[i] = bonuses(r.day, (anchor, anchor))[0]
    return scores


def ranked(question, reports, similarities):
    order = np.argsort(-similarities, kind="stable")
    reason, event, side = event_hint(question, reports)
    topic = topic_hint(question, reports, order)
    hints = {
        "event": boost(reports, event, side),
        "topic": boost(reports, topic),
        "position": boost(reports, topic, positions=True),
        "dated": np.array([float(r.day is not None) for r in reports]),
    }
    orders = {"dense": order}
    for name, score in hints.items():
        orders[name] = np.argsort(-(similarities + 0.20 * score), kind="stable")
    return orders, {
        "decision": reason,
        "side": side,
        "topic_seed": int(topic is not None),
        "event_neighbors": int(np.count_nonzero(hints["event"])),
        "topic_neighbors": int(np.count_nonzero(hints["topic"])),
    }


def lexical_day(masked, reports):
    """Localize from date-free text. Never accepts vectors, prior rankings or answers."""
    query = keywords(masked)

    def score(r):
        return len(query & r.words) / math.sqrt(max(1, len(query) * len(r.words)))

    dated = [r for r in reports if r.day]
    best = max(dated, key=score, default=None)
    return best.day if best and score(best) > 0 else None
