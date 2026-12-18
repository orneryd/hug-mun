"""Import user assertions before seeing questions. Source intervals are half open."""

import re
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby

from fields_ingest import NUMBER, STAMP, parse
from independent_gate import INVALID, SPECIFIC, day, features, keys
from joint_refs import ASK, UNSAFE
from premise_ingest import PRESENT
from reader import digest

UNIT = r"(?P<n>[1-9]\d{0,3}|" + "|".join(NUMBER[1:]) + r") (?P<u>days?|weeks?)"
DURATION = re.compile(
    r"(?:it|that|this) lasted (?:exactly )?" + UNIT + r"[.!]?", re.IGNORECASE
)
AFTER = re.compile(
    r"(?<!\S)(?:(?:the )?(?:next|following) day|" + UNIT + r" later)\b", re.IGNORECASE
)
BEGIN = re.compile(r"^(?:I|we|they|she|he) (?:started|began) .+", re.IGNORECASE)
DENY = re.compile(
    r"\b(?:will|would|going to|expect\w*|intent\w*|hope\w*|want\w*|aim\w*|may have|"
    r"more than|less than|at least|up to|over|under|approximately|some|should|scheduled|supposed|propos\w*|could|if|wish\w*|tried|attempted|"
    r"today|yesterday|tomorrow|ago|last week|time anchor|report date|"
    r"by|before|until|cancel\w*|didn['’]t|wasn['’]t|haven['’]t|"
    r"due|almost|about|roughly|approx\w*|around|nearly|instead|or)\b",
    re.IGNORECASE,
)
SUBJECT = re.compile(r"^(?:I|we|he|she|they)\b", re.IGNORECASE)
GAP = re.compile(r"[\s.,;:!–—-]*(?:(?:and|then|but|so)\s+)?", re.IGNORECASE)
META = re.compile(
    r"^(?:today|time anchor|reference date|current date|report date)\b", re.IGNORECASE
)


def amount(m):
    if not m["n"]:
        return 1
    num = m["n"].lower()
    return (int(num) if num.isdigit() else NUMBER.index(num)) * (
        7 if m["u"].lower().startswith("week") else 1
    )


def independent(text):
    return bool(
        text
        and not any(p.search(text) for p in (DENY, INVALID, UNSAFE, SPECIFIC, ASK))
        and not any(c in text for c in '?“”"')
    )


def event(text):
    # A date or relative phrase may precede a first-person report.
    body = STAMP.sub("", text).strip(" ,.:;-")
    body = (
        re.sub(r"^on\s*[, ]*", "", body, flags=re.IGNORECASE)
        if re.match(r"^on\b", body, re.IGNORECASE)
        else body
    )
    body = AFTER.sub("", body).strip(" ,.:;-")
    x = parse(body)
    if not (
        SUBJECT.match(body)
        and x["occurred"]
        and x["action"] not in PRESENT
        and x["safe"]
        and independent(text)
    ):
        return None
    return x


def date_only(text):
    rest = STAMP.sub("", text).strip(" ,.:;-!").lower()
    return rest in ("", "on", "that was on", "it was on", "this was on", "the date was")


def near(rows, i, j, raw):
    if not 0 <= j < len(rows) or abs(i - j) != 1:
        return False
    a, b = sorted((i, j))
    gap = raw[rows[a]["hi"] : rows[b]["lo"]]
    return bool(GAP.fullmatch(gap)) and gap.count("\n") <= 1


def collect(scope, raw, rows):
    counts = Counter()
    index = defaultdict(list)
    manifest = []
    edges = []
    for turn, cells in groupby(rows, lambda x: x["turn"]):
        group = list(cells)
        text = raw[turn]
        parts = []
        for r in group:
            assert r["scope"] == scope and 0 <= r["lo"] < r["hi"] <= len(text)
            if parts:
                assert parts[-1]["hi"] <= r["lo"]
            q = text[r["lo"] : r["hi"]]
            key = digest([scope, turn, r["lo"], r["hi"], q])
            manifest.append(key)
            parts.append(r | {"quote": q, "key": key})
        # No anchor, explicit delay or duration in this report.
        if not any(
            r["day"] or AFTER.search(r["quote"]) or DURATION.fullmatch(r["quote"])
            for r in parts
        ):
            continue
        nodes = {}
        proposals = defaultdict(list)
        for i, r in enumerate(parts):
            q = r["quote"]
            if not r["day"] or not independent(q) or META.match(q):
                continue
            if date_only(q):
                options = []
                for j in (i - 1, i + 1):
                    if not near(parts, i, j, text):
                        continue
                    v = parts[j]
                    if (
                        v["precision"] == "none"
                        and event(v["quote"])
                        and not AFTER.search(v["quote"])
                    ):
                        options.append(j)
                if len(options) == 1:
                    proposals[options[0]].append(i)
                elif options:
                    counts["ambiguous"] += 1

        for i, r in enumerate(parts):
            q = r["quote"]
            if len(proposals[i]) > 1:
                counts["ambiguous"] += 1
                continue
            anchor = parts[proposals[i][0]] if proposals[i] else r
            method = "neighbor" if proposals[i] else "direct"
            args = None
            delta = 0
            prior = nodes.get(i - 1) if near(parts, i, i - 1, text) else None
            if anchor["day"] and anchor["safe"] and not AFTER.search(q):
                if method == "direct" and (
                    anchor["relation"] not in ("on", "") or date_only(q)
                ):
                    continue
                args = event(q)
                if not args:
                    continue
                pos = ordinal = day(anchor)
                root = r["key"]
                history = [i] if not proposals[i] else sorted([i, proposals[i][0]])
                clock = {k: anchor[k] for k in ("year", "month", "day", "precision")}
            elif prior and r["precision"] == "none" and independent(q):
                duration = DURATION.fullmatch(q)
                after = list(AFTER.finditer(q))
                if (
                    duration
                    and BEGIN.match(prior["quote"])
                    and not re.search(r"\b(?:and|or)\b", prior["quote"], re.IGNORECASE)
                ):
                    method = "duration"
                    delta = amount(duration)
                    args = {
                        "actor": prior["actor"],
                        "action": "end",
                        "count": 0,
                        "object": prior["object"],
                    }
                elif len(after) == 1 and (
                    after[0].start() == 0 or not q[after[0].end() :].strip(" .!,")
                ):
                    method = "offset"
                    delta = amount(after[0])
                    args = event(q)
                if not args or not delta:
                    continue
                pos = prior["pos"] + delta
                ordinal = pos if prior["ordinal"] else 0
                if ordinal > date.max.toordinal():
                    continue
                dt = date.fromordinal(ordinal) if ordinal else None
                clock = {
                    "year": dt.year if dt else 0,
                    "month": dt.month if dt else 0,
                    "day": dt.day if dt else 0,
                    "precision": "derived" if dt else "offset",
                }
                history = prior["history"] + [i]
                root = prior["root"]
            else:
                continue
            node = (
                r
                | args
                | clock
                | {
                    "ordinal": ordinal,
                    "pos": pos,
                    "root": root,
                    "method": method,
                    "planned": False,
                    "occurred": True,
                    "history": history,
                    "terms": features(q),
                    "keys": keys(q),
                    "sources": [(parts[j]["key"], parts[j]["quote"]) for j in history],
                }
            )
            if delta:
                node["parent"] = prior["key"]
                node["delta"] = delta
                edges.append((prior, node))
            nodes[i] = node
            counts[method] += 1
            index[turn].append(node)
    assert len(set(manifest)) == len(manifest) == len(rows)
    counts["assertions"] = len(rows)
    return index, edges, counts, digest(manifest)
