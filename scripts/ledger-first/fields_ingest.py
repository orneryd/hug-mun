"""Question-blind event proposals from the original user reports."""

import re
import sys
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path

import snowballstemmer

from clock_dates import MONTHS, D, M
from joint_diagnostic import spans
from leads_luna import write
from measure import save, sha
from reader import load

NUMBER = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
CARDINAL = re.compile(r"\b(\d{1,5}|" + "|".join(NUMBER) + r")\b", re.IGNORECASE)
STAMP = re.compile(
    rf"(?<![\w-])(?:(\d{{4}})-(\d{{2}})-(\d{{2}})|({M})(?:\s+({D}))?(?:,?\s+(\d{{4}}))?)(?![\w-])",
    re.IGNORECASE,
)
REL = re.compile(
    r"\b(by|before|due(?: on)?|deadline(?: is| of)?|until|after|on|in|since|as of|from|through)\s*$",
    re.IGNORECASE,
)
HEAD = re.compile(
    r"^(?:(?:when|then|that|and|but|so|because|after|once|if)\s+)*(?P<actor>[a-z]+)(?:'ve|’ve|'ll|’ll)?\s+(?:(?P<modal>will|shall|must|should|can|have|has|had|am|is|are|was|were)\s+)?(?:(?:just|already|finally|successfully|recently|also|actually|now)\s+)*(?:(?P<intent>plan(?:s|ned|ning)?|aim(?:s|ed|ing)?|intend(?:s|ed|ing)?|need(?:s|ed)?|want(?:s|ed)?|hope[sd]?|expect(?:s|ed)?|scheduled|trying|going|supposed|set)\s+to\s+)?(?P<verb>[a-z]{2,})\b(?P<tail>.*)",
    re.IGNORECASE,
)
STOP = re.compile(
    r"^(?:(?:a|an|the|our|my|your|his|her|their|its|some|first|last|next|final|new)\s+)+",
    re.IGNORECASE,
)
CUT = re.compile(
    r"\b(?:at|in|by|of|on|to|with|as|about|before|after|from|due|for|under|over|and|or|but|that|which|when|during|until|this|into|through|without|since|using|last|next)\b|[.,;:!?()\n]",
    re.IGNORECASE,
)
UNSAFE = re.compile(
    r"\b(?:not|never|didn't|won't|can't|cannot|no longer|maybe|might|would|could|if|unless|instead|actually|correction|corrected|updated|cancell?ed|hypothetical|either|or)\b",
    re.IGNORECASE,
)
AUX = {
    "am",
    "is",
    "are",
    "have",
    "has",
    "was",
    "were",
    "can",
    "may",
    "might",
    "will",
    "should",
    "would",
    "could",
    "do",
    "did",
    "the",
    "my",
    "your",
    "a",
    "an",
    "to",
    "i",
    "we",
    "not",
}
STEM = snowballstemmer.stemmer("english")


@lru_cache(maxsize=32000)
def stem(word):
    return STEM.stemWord(word.lower())


def calendar_fields(text):
    empty = {"year": 0, "month": 0, "day": 0, "precision": "none", "relation": ""}
    matches = list(STAMP.finditer(text))
    if not matches:
        return empty
    if len(matches) == 2:
        a, b = matches
        if (
            a[4]
            and b[4]
            and b[5]
            and not (a[5] or a[6])
            and a[4].lower() == b[4].lower()
            and text[a.end() : b.start()].strip().lower() in {"by", "before"}
            and text[: a.start()].lower().endswith("in ")
        ):
            matches = [b]
    if len(matches) != 1:
        return empty | {"precision": "multiple"}
    m = matches[0]
    rel = REL.search(text[: m.start()])
    relation = rel[1].lower() if rel else ""
    if relation.startswith(("due", "deadline")):
        relation = "by"
    try:
        if m[1]:
            y, mo, day = map(int, m.group(1, 2, 3))
            date(y, mo, day)
        else:
            y = int(m[6]) if m[6] else 0
            mo = MONTHS[m[4].rstrip(".").lower()]
            day = int(re.match(r"\d+", m[5])[0]) if m[5] else 0
            if m[6] and not y:
                raise ValueError
            if not (day or y or relation):
                return empty
            date(y or 2000, mo, day or 1)
    except (ValueError, KeyError):
        return empty | {"precision": "invalid", "relation": relation}
    return {
        "year": y,
        "month": mo,
        "day": day,
        "precision": ("full" if y else "month-day")
        if day
        else ("year-month" if y else "month"),
        "relation": relation,
    }


def arguments(text):
    s = re.sub(r"^[\s*•-]+", "", text)
    m = HEAD.match(s)
    empty = {
        "actor": "",
        "action": "",
        "object": "",
        "count": 0,
        "plan": False,
        "occurred": False,
    }
    if not m:
        return empty
    actor = m["actor"].lower()
    named = m["actor"][0].isupper() and actor not in AUX | {
        "what",
        "when",
        "how",
        "today",
        "this",
        "please",
        "there",
        "as",
        "why",
    }
    if not named and actor not in ("i", "we", "you", "he", "she", "they"):
        return empty
    action = m["verb"].lower()
    if action in AUX:
        return empty | {"actor": actor}
    tail = STOP.sub("", m["tail"].strip())
    count = CARDINAL.match(tail)
    amount = 0
    if count and not re.match(r"[.,:/%-]\d?", tail[count.end() :]):
        amount = int(count[1]) if count[1].isdigit() else NUMBER.index(count[1].lower())
        tail = tail[count.end() :].lstrip()
    obj = CUT.split(tail, 1)[0].strip().lower()
    if not re.fullmatch(r"[a-z]+(?:\s+[a-z]+){0,2}", obj):
        obj = ""
    plan = bool(
        m["intent"]
        or (m["modal"] or "").lower() in {"will", "shall", "must", "should"}
        or re.search(r"['’]ll\b", s)
    )
    occurred = not plan and (
        action.endswith("ed")
        or action
        in {
            "met",
            "sent",
            "got",
            "went",
            "bought",
            "took",
            "began",
            "made",
            "wrote",
            "gave",
            "saw",
            "ran",
            "won",
        }
    )
    return {
        "actor": actor,
        "action": stem(action),
        "object": " ".join(stem(w) for w in obj.split()),
        "count": amount,
        "plan": plan,
        "occurred": occurred,
    }


def parse(text):
    cal = calendar_fields(text)
    args = arguments(text)
    return (
        cal
        | args
        | {
            "safe": not bool(
                UNSAFE.search(text)
                or "?" in text
                or cal["precision"] in {"invalid", "multiple"}
            )
        }
    )


def import_scope(scope, raw):
    for t, text in raw:
        clean = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text)
        for lo, hi, quote in spans(clean, "split"):
            assert quote == text[lo:hi]
            yield {"scope": scope, "turn": t, "lo": lo, "hi": hi, **parse(quote)}


def ingest(root, lab):
    folder = lab / "store"
    folder.mkdir(exist_ok=True)
    inventory = []
    for path in sorted((root / "inputs").glob("*.json")):
        raw = load(path)
        rows = list(import_scope(path.stem, raw))
        out = folder / path.name
        write(out, rows)
        counts = Counter(r["precision"] for r in rows)
        inventory.append(
            {
                "scope": path.stem,
                "reports": len(raw),
                "assertions": len(rows),
                **{
                    field: sum(bool(r[field]) for r in rows)
                    for field in (
                        "actor",
                        "action",
                        "object",
                        "count",
                        "plan",
                        "occurred",
                    )
                },
                "deadline": sum(r["relation"] in ("by", "before") for r in rows),
                **{
                    k: counts[k]
                    for k in (
                        "full",
                        "month-day",
                        "year-month",
                        "month",
                        "multiple",
                        "invalid",
                        "none",
                    )
                },
                "input_sha": sha(path),
                "store_sha": sha(out),
            }
        )
    assert len(inventory) == 100
    save(lab / "inventory.csv", inventory)
    print(
        {
            k: sum(r[k] for r in inventory)
            for k, v in inventory[0].items()
            if isinstance(v, int)
        }
    )


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
