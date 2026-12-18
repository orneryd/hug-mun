"""Resolve occurrence only. Preserve offsets and retain unresolved differences."""

import re
from collections import defaultdict

from fields_ingest import HEAD, NUMBER, STAMP, calendar_fields, stem
from joint_refs import SENTENCE
from premise_ingest import mentions
from premise_trial import quote
from semantic_ingest import NOUNS, prepare

ID = re.compile(
    r"\b(sprint|phase|chapter|version|session|module|task|episode|stage|step|"
    r"milestone|week|day|lesson|section|unit|part|item|order|ticket|batch|lot|"
    r"room|page|volume|revision|exercise|group|case|project|invoice|model)"
    r"\s+#?(\d+(?:\.\d+)*)\b",
    re.IGNORECASE,
)
SCORE = re.compile(
    r"\b(score|accuracy|grade)(?:\s+of)?\s+(\d+(?:\.\d+)?%?)", re.IGNORECASE
)
NOTE = re.compile(
    r"\s+(?:with|including) (?:a |an )?(?:note|comment|annotation) (?:about|on) ([^,;.!?]+)$",
    re.IGNORECASE,
)
RELATIVE = re.compile(
    r"\b(?:this|next|last|past|previous|current)\s+(?:day|week|month|year|quarter|term|weekend)\b|\b(?:yesterday|today|tomorrow|ago|recently|earlier|later)\b",
    re.IGNORECASE,
)
STOP = re.compile(
    r"(?:,\s*|\s+)(?=(?:(?:and|but|so|because|then)\s+)?(?:I\b|we\b|what|how|where|is that|should|can |could |would |do |does |did |why|when |any |please ))",
    re.IGNORECASE,
)
DEST = re.compile(r"\b(to|from)\s+([a-z]+)$", re.IGNORECASE)
TRAIL = re.compile(r"\s*->->\s*[\d,]+\s*$")


def span(row, raw, extend):
    """Extend through adjacent qualifiers, keeping the whole sentence for audit."""
    text = TRAIL.sub("", raw[row["turn"]])
    sentence = SENTENCE.match(text, row["lo"])
    assert sentence and sentence.end() >= row["hi"]
    end = row["hi"]
    if extend:
        rest = text[end : sentence.end()].rstrip(".?!")
        cut = STOP.search(rest)
        end += cut.start() if cut else len(rest)
    return text[row["lo"] : end].rstrip(" ,."), end, sentence.end()


def typed_object(row, raw):
    """Recover a leading numbered object only if role checks also pass on its type."""
    if row["object"] or row["kind"] == "denial":
        return row
    text = quote(row, raw)
    head = HEAD.match(text)
    if not head:
        return row
    key = ID.match(
        text, head.start("tail") + len(head["tail"]) - len(head["tail"].lstrip())
    )
    if not key:
        return row
    message = raw[row["turn"]]
    clean = message[: row["lo"] + key.end(1)] + message[row["lo"] + key.end() :]
    for check in mentions(row["scope"], row["turn"], clean, "guarded"):
        if (
            check["kind"] == row["kind"]
            and check["lo"] == row["lo"]
            and check["actor"] == row["actor"]
            and check["safe"]
            and check["object"] == stem(key[1].lower())
        ):
            return row | {"object": check["object"], "safe": True}
    return row


def extract(x, raw, extend):
    text, end, sentence_end = span(x, raw, extend)
    row = typed_object(x, raw)
    obj = row["object"].split()
    fields = {
        "scope": row["scope"],
        "actor": row["actor"],
        "action": row["action"],
        "object": obj[-1] if obj else "",
        "modifier": " ".join(obj[:-1]),
        "count": str(row["count"] or ""),
    }
    cal = calendar_fields(text)
    for k in ("year", "month", "day", "relation"):
        fields[k] = str(cal[k] or "")
    head = HEAD.match(text)
    tail = head["tail"].strip().casefold() if head else ""
    bad = cal["precision"] in ("invalid", "multiple") or bool(RELATIVE.search(text))
    if note := NOTE.search(tail):
        fields["note"] = note[1]
        tail = tail[: note.start()]
    for regex in (ID, SCORE):
        for m in regex.finditer(tail):
            key = m[1].lower()
            if key in fields and fields[key] != m[2]:
                bad = True
            fields[key] = m[2]
    if cal["month"]:
        tail = STAMP.sub(" @date ", tail)
        tail = re.sub(r"\b(?:on|in)\s+@date", " ", tail)
    if m := DEST.search(tail.strip()):
        fields[m[1]] = m[2]
    tokens = re.findall(r"\w+|[^\s\w]", tail)
    if tokens and tokens[0] in NUMBER:
        tokens[0] = str(NUMBER.index(tokens[0]))
    core = [NOUNS.get(w, w) for w in tokens if w != ","]
    anchor = bool(
        obj and (len(obj) > 1 or row["count"] or cal["day"] or ID.search(tail))
    )
    return row | {
        "slots": fields,
        "extra_end": end,
        "sentence_end": sentence_end,
        "residual": core,
        "unknown": bad,
        "strong": anchor,
    }


def index(rows, raw, extend=True):
    found = {}
    groups = defaultdict(list)
    for x in prepare(rows, raw):
        a = extract(x, raw, extend)
        found[a["id"]] = a
        if a["kind"] in ("report", "denial"):
            groups[bucket(a)].append(a)
    return found, groups


def bucket(a):
    return tuple(a["slots"][k] for k in ("scope", "actor", "action", "object"))


def compare(p, r):
    a, b = p["slots"], r["slots"]
    return [
        {
            "name": k,
            "left": a.get(k, ""),
            "right": b.get(k, ""),
            "required": k != "note",
        }
        for k in sorted(a.keys() | b.keys())
    ]


def clash(f):
    return bool(f["left"] and f["right"] and f["left"] != f["right"])


def gap(f):
    return f["required"] and bool(f["left"]) != bool(f["right"])


def assess(p, r, groups):
    peers = groups[bucket(p)]
    rivals = sum(
        x["kind"] == "report"
        and x["id"] != r["id"]
        and not any(map(clash, compare(p, x)))
        for x in peers
    )
    return {
        "fields": compare(p, r),
        "independent": bool(
            p["safe"]
            and r["safe"]
            and p["kind"] == "premise"
            and r["kind"] == "report"
            and all(bucket(p))
            and all(bucket(r))
            and p["turn"] > 0
            and r["turn"] > 0
            and p["turn"] != r["turn"]
            and p["core"] != r["core"]
            and p["wording"] != r["wording"]
            and r in peers
        ),
        "anchored": p["strong"] and r["strong"],
        "unresolved": p["unknown"] or r["unknown"] or p["residual"] != r["residual"],
        "denied": any(x["kind"] == "denial" for x in peers),
        "rivals": rivals,
    }


def decision(e, vote):
    bad = list(map(clash, e["fields"]))
    missing = list(map(gap, e["fields"]))
    if any(bad) or e["denied"]:
        level = 0
    elif (
        e["independent"]
        and e["anchored"]
        and not e["unresolved"]
        and not e["rivals"]
        and not any(missing)
    ):
        level = 2
    else:
        level = 1
    return [bad, missing, level, level == 2 and vote == "S"]
