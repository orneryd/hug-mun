"""Extract report and premise mentions before any benchmark questions are read."""

import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from clauses import csv_rows
from fields_ingest import HEAD as ARGUMENTS
from fields_ingest import STAMP, parse
from joint_refs import SENTENCE
from leads_luna import write
from measure import save, sha
from reader import digest, load
from request_ingest import DOUBT, HEAD, classify

SUBJECT = r"(?:I|[Ww]e|[A-Z][a-z]+)"
# The same short core can occur after a relative or temporal clause boundary.
CUE = re.compile(
    r"(?i:\b(?:now that|given that|considering that|after|since|when|because|where|once|that|as|how|why|while)\s+)(?="
    + SUBJECT
    + r"\b)"
)
OPEN = re.compile(
    r"^(?:(?:[Aa]nd|[Bb]ut|[Ss]o|[Tt]hen|[Yy]esterday|[Tt]oday)\s+)*(?="
    + SUBJECT
    + r"\b)"
)
STOP = re.compile(
    r"[,;:?!](?!\s*\d{4}\b)|\s+(?:and|but|so|which|because|while|since|after|when|before)\s+",
    re.IGNORECASE,
)
NO = re.compile(
    r"\b(?:if|unless|hypothetical|imagine|suppose|whether|assuming|pretend|might|would have|could have|not sure|probably|maybe)\b|[\"“”]",
    re.IGNORECASE,
)
NEG = re.compile(
    r"\b(?:never|not|didn['’]t|haven['’]t|hasn['’]t|did not|have not|has not|had not)\s+",
    re.IGNORECASE,
)
AMBIG = re.compile(
    r"\b(?:again|another|second|third|other|different|instead|next|previous|repeated|twice|first|last|new|wrong|correction|cancelled|canceled|actually|almost|nearly|planned|hoped|tried|wanted|intended|expected)\b",
    re.IGNORECASE,
)
INVALID = {
    "it",
    "that",
    "this",
    "one",
    "something",
    "them",
    "him",
    "her",
    "you",
    "me",
    "us",
    "there",
    "what",
    "some",
    "which",
    "who",
    "when",
    "how",
    "why",
    "where",
    "they",
    "these",
    "those",
    "she",
    "he",
    "my",
    "the",
}
CORE = ("actor", "action", "object")
DATE = ("year", "month", "day", "relation")


def normalized(s):
    return " ".join(re.findall(r"[a-z0-9]+", s.casefold()))


# Only the amended variant uses the literal complement. Leave all numeric
# and subject qualifiers in place, apart from an explicitly marked date.
PRESENT = {
    "need",
    "feed",
    "speed",
    "bleed",
    "breed",
    "seed",
    "shed",
    "weed",
    "proceed",
    "succeed",
    "exceed",
    "embed",
    "spread",
    "read",
    "bid",
    "lead",
}


def complement(text):
    head = ARGUMENTS.match(text)
    if not head or head["verb"].lower() in PRESENT:
        return ""
    tail = head["tail"]
    for match in reversed(list(STAMP.finditer(tail))):
        qualifier = re.search(r"\b(?:on|in)\s+$", tail[: match.start()], re.IGNORECASE)
        if qualifier:
            tail = tail[: qualifier.start()] + tail[match.end() :]
    value = " ".join(tail.strip(" .").casefold().split())
    return digest(value) if value else ""


def boundary(raw, start, guarded):
    for m in STOP.finditer(raw, start):
        i = m.start()
        if (
            guarded
            and raw[i] == ","
            and i
            and raw[i - 1].isdigit()
            and raw[i + 1 : i + 2].isdigit()
        ):
            continue
        return i
    return len(raw)


def canonical(clause):
    m = ARGUMENTS.match(clause)
    return digest(normalized(clause[m.start("verb") :] if m else clause))


def mentions(scope, turn, text, specific=False):
    text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text)
    for m in SENTENCE.finditer(text):
        raw = m[0].strip()
        if not raw:
            continue
        offset = m.start() + len(m[0]) - len(m[0].lstrip())
        _, flags = classify(text, offset, offset + len(raw))
        question = flags[4]
        if question:
            yield {
                "kind": "request",
                "lo": offset,
                "hi": offset + len(raw),
                "turn": turn,
            }
        starts = set()
        opener = OPEN.match(raw)
        if opener and not HEAD.match(raw):
            starts.add(opener.end())
        if question:
            starts.update(c.end() for c in CUE.finditer(raw))
        if NO.search(raw) or (
            question
            and re.search(
                r"\b(?:did I|am I|have I|was I|didn[’']t I|right|correct)\s*\?",
                raw,
                re.IGNORECASE,
            )
        ):
            continue
        for start in sorted(starts):
            end = boundary(raw, start, specific == "guarded")
            clause = raw[start:end].strip().rstrip(".")
            if not 5 <= len(clause) <= 500:
                continue
            x = parse(clause)
            negative = NEG.search(clause)
            if negative and not question:
                x = parse(NEG.sub("", clause))
                kind = "denial"
            elif x["plan"]:
                kind = "intention"
            elif x["occurred"]:
                kind = "premise" if question else "report"
            else:
                continue
            if x["actor"] in INVALID or not x["actor"] or not x["action"]:
                continue
            # Preserve unknown roles for search. No support from incomplete identities.
            obj = x["object"]
            safe = bool(
                x["safe"]
                and not negative
                and not DOUBT.search(STAMP.sub(" ", clause))
                and not AMBIG.search(clause)
                and not re.search(
                    r"\b(?:their|his|her|your|any|some|every|all|each|no|neither|only)\b",
                    clause,
                    re.IGNORECASE,
                )
                and obj
                and obj not in INVALID
                and not re.search(r"\b(?:zero|0)\b", clause, re.IGNORECASE)
                and x["relation"] in ("", "on", "in", "at")
            )
            if specific:
                tail = complement(clause)
                if specific == "guarded" and any(
                    clause.count(a) != clause.count(b) for a, b in ("[]", "()", "{}")
                ):
                    safe = False
                if not tail and kind in ("premise", "report"):
                    continue
                if re.fullmatch(
                    r"(?:help|support|advice|explan|progress|goal|thing|up|out|down|back|more)",
                    obj,
                ):
                    safe = False
            lo = offset + start
            assert text[lo : lo + len(clause)] == clause
            yield {
                "scope": scope,
                "turn": turn,
                "lo": lo,
                "hi": lo + len(clause),
                "kind": kind,
                "safe": safe,
                "wording": digest(normalized(raw)),
                "core": canonical(clause)
                if specific == "guarded"
                else digest(normalized(clause)),
                **({"guarded": True} if specific == "guarded" else {}),
                **({"tail": tail} if specific else {}),
                **{k: x[k] for k in (*CORE, *DATE, "count")},
            }


def identity(x):
    return tuple(x[k] for k in CORE)


def incompatible(a, b):
    return (
        a.get("tail") != b.get("tail")
        or a["count"] != b["count"]
        or any(a[k] and b[k] and a[k] != b[k] for k in DATE)
    )


def evidence(p, r):
    return bool(
        p["kind"] == "premise"
        and r["kind"] == "report"
        and p["safe"]
        and r["safe"]
        and p["scope"]
        and p["scope"] == r["scope"]
        and p["turn"] > 0
        and r["turn"] > 0
        and p["turn"] != r["turn"]
        and p["wording"] != r["wording"]
        and all(identity(p))
        and identity(p) == identity(r)
        and not incompatible(p, r)
        and (not p.get("guarded") or p["core"] != r["core"])
    )


def decide(p, others):
    reports = [
        r
        for r in others
        if r["kind"] == "report"
        and r["scope"] == p["scope"]
        and identity(r) == identity(p)
    ]
    denied = any(
        r["kind"] == "denial"
        and r["scope"] == p["scope"]
        and identity(r) == identity(p)
        for r in others
    )
    # Pairwise comparison catches mutually inconsistent dates even for an undated premise.
    conflict = denied or any(
        incompatible(a, b) for a, b in combinations([p, *reports], 2)
    )
    matches = [r for r in reports if evidence(p, r)]
    pair = next(
        (
            (a, b)
            for a, b in combinations(matches, 2)
            if a["turn"] != b["turn"]
            and a["core"] != b["core"]
            and a["wording"] != b["wording"]
        ),
        None,
    )
    return {
        "conflict": conflict,
        "level": 0 if conflict or not matches else 2 if pair else 1,
        "links": [x["id"] for x in (pair or matches[:1])],
    }


def ingest(root, prior, lab, specific=False):
    folder = lab / "claims"
    folder.mkdir(exist_ok=True)
    inventory = []
    for r in csv_rows(prior / "inventory.csv"):
        scope = r["scope"]
        path = root / "inputs" / (scope + ".json")
        assert sha(path) == r["input_sha"]
        rows = []
        groups = defaultdict(list)
        counts = Counter()
        for t, text in load(path):
            for x in mentions(scope, t, text, specific):
                counts[x["kind"]] += 1
                if x["kind"] == "request":
                    continue
                x["id"] = len(rows)
                rows.append(x)
                groups[identity(x)].append(x)
        for x in rows:
            if x["kind"] != "premise":
                continue
            others = (
                [a for a in groups[identity(x)] if a["kind"] in ("report", "denial")]
                if all(identity(x))
                else []
            )
            x["candidates"] = [a["id"] for a in others]
            x.update(decide(x, others))
            counts["eligible"] += int(x["safe"])
            counts["linked"] += int(bool(others))
            counts["conflict"] += int(x["conflict"])
            counts["one"] += int(x["level"] >= 1)
            counts["two"] += int(x["level"] >= 2)
        dest = folder / path.name
        write(dest, rows)
        inventory.append(
            {
                "scope": scope,
                **{
                    k: counts[k]
                    for k in (
                        "request",
                        "intention",
                        "report",
                        "denial",
                        "premise",
                        "eligible",
                        "linked",
                        "conflict",
                        "one",
                        "two",
                    )
                },
                "input_sha": r["input_sha"],
                "claims_sha": sha(dest),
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
    ingest(
        *map(Path, sys.argv[1:4]),
        specific="guarded"
        if sys.argv[4:] == ["--guarded"]
        else sys.argv[4:] == ["--specific"],
    )
