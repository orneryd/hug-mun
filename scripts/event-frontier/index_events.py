"""Postings for the whole source. The question only opens its own verb lists."""

from collections import defaultdict
from typing import NamedTuple

from contribution import TIME, TOKEN, request
from grammar_vote import SKIP, events
from target import DAY

REFERENCE = {
    "she",
    "her",
    "he",
    "him",
    "it",
    "they",
    "them",
    "this",
    "that",
    "those",
    "these",
}


class Mention(NamedTuple):
    key: str
    position: int
    verb: str
    actor: str
    obj: str
    terms: frozenset
    dates: frozenset
    flags: frozenset
    refs: frozenset


def materialize(key, text, span):
    lo, hi, a, b, _, actor, obj, flags = span
    assert 0 <= lo <= a < b <= hi <= len(text)
    event = next(events(text, key, [span]))
    terms = (
        request(text[lo:hi])[0]
        - set(TOKEN.findall(text[a:b].casefold()))
        - {event.lemma}
        - SKIP
    )
    dates = {
        w
        for w in terms
        if w in DAY or w in TIME or ":" in w or (len(w) == 4 and w.isdigit())
    }
    return Mention(
        key,
        a,
        event.lemma,
        event.actor,
        event.patient,
        frozenset(terms),
        frozenset(dates),
        frozenset(flags),
        frozenset(
            field
            for field, pair in (("actor", actor), ("obj", obj))
            if pair and text[slice(*pair)].casefold() in REFERENCE
        ),
    )


def compatibility(q, r):
    """A missing field earns no points and cannot force identity."""
    if not q.verb or q.verb != r.verb:
        return "verb"
    count = 0
    for x, y in ((q.actor, r.actor), (q.obj, r.obj)):
        if x and y:
            if x != y:
                return "conflict"
            count += 1
    terms = q.terms & r.terms
    if not count and not terms:
        return "anchor"
    return (count, len(q.dates & r.dates), len(terms))


class Index:
    def __init__(self, docs, rows):
        self.docs = docs
        self.by_verb = defaultdict(lambda: defaultdict(list))
        self.size = 0
        self.unsupported = 0
        for key, spans in rows.items():
            for span in spans:
                if span[3] - span[2] > 240:
                    self.unsupported += 1
                    continue
                self.by_verb[span[4].casefold()][key].append(span)
                self.size += 1

    def search(self, questions, source_to_target, reasons=None, signals=None):
        # The caller supplies only authorized source/target pairs.
        result = {}
        for q in questions:
            candidates = self.by_verb.get(q.verb, {})
            for source in candidates.keys() & source_to_target.keys():
                key = source_to_target[source]
                for span in candidates[source]:
                    r = materialize(source, self.docs[source]["content"], span)
                    v = compatibility(q, r)
                    if isinstance(v, str):
                        if reasons is not None and (
                            key not in reasons or v == "anchor"
                        ):
                            reasons[key] = v
                        continue
                    if signals is not None and q.refs:
                        if r.refs:
                            signals["any_ref"].add(key)
                        if q.refs & r.refs:
                            signals["same_ref"].add(key)
                        if any(getattr(r, slot) for slot in q.refs):
                            signals["named_ref"].add(key)
                    # Never pool fields across mentions. Stable provenance on ties.
                    witness = (v, -q.position, -r.position, source, r.flags)
                    if key not in result or witness[:4] > result[key][:4]:
                        result[key] = witness
        return result
