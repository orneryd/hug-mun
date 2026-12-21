"""One immutable request and two optional retrieval strings. No rewrite executes."""

import re
from dataclasses import dataclass

WORDS = re.compile(r"[\w]+(?:[./:’'\-][\w]+)*%?", re.UNICODE)
COUNT = re.compile(
    r"\b(?:mention|give|show|provide|return|list|include|use|in)\s+"
    r"(?:(?:only|and|exactly|just|precisely|at most|at least)\s+)*"
    r"(?P<count>\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)"
    r"\s+(?:items?|entries|points?|lines?|examples?|words?|sentences?|bullet points?)"
    r"(?=\s*(?:[.?!,;:)]|$))",
    re.IGNORECASE,
)
FILLER = {
    "a",
    "an",
    "the",
    "and",
    "of",
    "to",
    "by",
    "for",
    "as",
    "it",
    "at",
    "does",
    "do",
    "is",
    "was",
    "are",
    "were",
    "had",
    "has",
    "have",
    "did",
    "i",
    "me",
    "my",
    "we",
    "our",
    "us",
    "you",
    "your",
    "can",
    "could",
    "would",
    "should",
    "when",
    "which",
    "what",
    "how",
    "who",
    "where",
    "why",
    "throughout",
    "in",
    "from",
    "with",
    "about",
    "on",
    "that",
    "this",
    "those",
    "these",
    "then",
    "there",
    "please",
    "provide",
    "list",
    "show",
    "give",
    "tell",
    "describe",
    "outline",
    "reconstruct",
    "summarize",
    "summarise",
    "overview",
    "summary",
    "complete",
    "comprehensive",
    "thorough",
    "detailed",
    "full",
    "overall",
    "various",
    "different",
    "key",
    "main",
    "aspects",
    "aspect",
    "each",
    "every",
    "all",
    "entire",
    "specific",
    "information",
    "details",
    "topics",
    "topic",
    "conversation",
    "conversations",
    "discussion",
    "discussions",
    "sequence",
    "order",
    "timeline",
    "chronological",
    "chronologically",
    "mention",
    "mentioned",
    "mentioning",
    "mentions",
    "brought",
    "up",
    "discussed",
    "discuss",
    "including",
    "include",
    "only",
    "items",
    "item",
    "answer",
    "response",
    "points",
}


@dataclass(frozen=True)
class Query:
    original: str
    body: str
    topic: str
    requests: tuple[str, ...]


def parse(text):
    if not text.strip():
        raise ValueError("empty request")
    requests = tuple(m.group() for m in COUNT.finditer(text))
    stripped = COUNT.sub(" ", text)
    body = re.sub(r"\s*\(\s*\)", "", stripped).strip(" \n\t.,;!?") if requests else text
    body = body or text
    keep = [
        w
        for w in WORDS.findall(body)
        if w.casefold() not in FILLER or (w.isupper() and len(w) > 1)
    ]
    return Query(text, body, " ".join(keep) or body, requests)
