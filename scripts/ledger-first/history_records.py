"""Question-blind state reports and effective dates, with append-only corrections."""

import re
from collections import defaultdict

from fields_ingest import STAMP, calendar_fields
from independent_gate import day
from reader import digest
from referent_ingest import history, versions

ACT = r"rated|recorded|marked|set|changed|updated|classified|assessed|listed|measured|described|scored|ranked|logged|met|called|visited|repaired|fixed|bought|sold"
CLAIM = re.compile(
    rf"^(I|we|she|he|they) ({ACT}) (my|our|his|her|their) (.+)$", re.IGNORECASE
)
EDIT = re.compile(
    r"^(?:correction\s*:\s*|to correct my earlier (?:report|message),\s*|I meant (?:to say )?(?:that )?)",
    re.IGNORECASE,
)
VALUE = re.compile(r"[\w%$£€+-]+(?:[.,]\d+)?(?: [\w%$£€+-]+){0,3}")
NAME = re.compile(r"[a-z]+(?: [a-z]+){0,4}")
UNSAFE = re.compile(
    r"\b(?:if|might|not|maybe|or|and|but|could|approximately|about|around|almost|roughly|over|under|yesterday|today|tomorrow|before|after|by|since|until|from|rather|instead|more|less)\b",
    re.IGNORECASE,
)
SENTENCE = re.compile(r"[^;\n]+?(?:[.!?](?=\s|$)|(?=[;\n]|$))")
PERSON = {"met", "called", "visited"}
ITEM = {"repaired", "fixed", "bought", "sold"}


def named(scope, text):
    """Return the identity, day ordinal, and reported value, or abstain."""
    if UNSAFE.search(text) or "?" in text:
        return None
    cal = calendar_fields(text)
    if cal["precision"] not in ("full", "month-day", "none"):
        return None
    if cal["precision"] != "none":
        m = STAMP.search(text)
        if not m or cal["relation"] != "on":
            return None
        left = text[: m.start()].rstrip()[:-2].strip()
        right = text[m.end() :].lstrip(" ,")
        if left and right:
            return None
        text = left or right
    m = CLAIM.fullmatch(text)
    if not m:
        return None
    actor, action, owner = [s.lower() for s in m.groups()[:3]]
    body = m[4]
    if action in PERSON:
        pair = re.fullmatch(r"([a-z]+),? ([A-Z][a-z]+)", body)
        if not pair:
            return None
        subject, value = pair.groups()
    elif action in ITEM:
        pair = re.fullmatch(r"([a-z]+) ([a-z]+)", body)
        if not pair:
            return None
        value, subject = pair.groups()
        if subject == "bike":
            subject = "bicycle"
    else:
        fields = re.split(r"\s+(?:as|to|at|is)\s+", body, flags=re.IGNORECASE)
        if len(fields) != 2:
            return None
        subject, value = fields
    if not NAME.fullmatch(subject.lower()) or not VALUE.fullmatch(value):
        return None
    key = {
        "scope": scope,
        "actor": actor,
        "action": action,
        "owner": owner,
        "subject": subject.lower(),
    }
    return key, day(cal), value.lower()


def request(scope, tick, text):
    parts = re.split(
        r"\s+because\s+", EDIT.sub("", text, count=1), maxsplit=1, flags=re.IGNORECASE
    )
    pair = re.split(r",\s*not\s+", parts[0], flags=re.IGNORECASE)
    if len(pair) != 2 or not VALUE.fullmatch(pair[1]):
        return None, None
    claim = named(scope, pair[0])
    if not claim:
        return None, None
    key, d, fresh = claim
    return {
        "key": key,
        "day": d,
        "tick": tick,
        "old": pair[1].lower(),
        "fresh": fresh,
    }, parts[1] if len(parts) == 2 else None


def choose(q, rows):
    matches = [
        r
        for r in rows
        if r["key"] == q["key"]
        and r["head"]["tick"] < q["tick"]
        and (not q["day"] or not r["day"] or r["day"] == q["day"])
    ]
    if len(matches) != 1:
        return None
    r = matches[0]
    if (
        q["day"]
        and r["day"] == q["day"]
        and r["head"]["value"] == q["old"]
        and q["fresh"]
        and q["old"] != q["fresh"]
    ):
        return r["id"]
    return None


class Timeline:
    def __init__(self, scope, previous_only=False):
        self.scope = scope
        self.previous_only = previous_only
        self.ledger = {}
        self.events = []
        self.trials = []
        self.index = defaultdict(list)
        self.previous = 0

    def report(self, turn, text):
        if turn <= self.previous:
            raise ValueError("report order")
        text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text)
        for m in SENTENCE.finditer(text):
            quote = m[0].strip().rstrip(".!")
            if not quote:
                continue
            uid = digest([self.scope, turn, m.start(), m.end(), m[0]])
            if EDIT.match(quote):
                self.correct(turn, uid, quote)
                continue
            if not CLAIM.match(quote) and not quote.lower().startswith("on "):
                continue
            parsed = named(self.scope, quote)
            if not parsed:
                continue
            key, d, value = parsed
            self.ledger[uid] = {
                "scope": self.scope,
                "key": key,
                "day": d,
                "head": uid,
                "source": quote,
                "case": {
                    "choice": {"targets": [value], "blocked": False},
                    "tick": turn,
                    "edits": [],
                    "reads": [turn - 1, turn],
                },
            }
            self.index[tuple(key.values())].append(uid)
        self.previous = turn

    def correct(self, turn, uid, quote):
        q, reason = request(self.scope, turn, quote)
        event = {
            "id": uid,
            "scope": self.scope,
            "turn": turn,
            "source": quote,
            "reason": reason,
            "CORRECTS": None,
            "SUPERSEDES": None,
            "old": q and q["old"],
            "new": q and q["fresh"],
        }
        self.events.append(event)
        if not q:
            return
        rows = []
        for k in self.index[tuple(q["key"].values())]:
            row = self.ledger[k]
            tick, value = versions(row["case"])[-1]
            if self.previous_only and tick != self.previous:
                continue
            rows.append(
                {
                    "key": row["key"],
                    "id": k,
                    "day": row["day"],
                    "head": {"tick": tick, "value": value},
                }
            )
        chosen = choose(q, rows)
        self.trials.append(({"request": q, "records": rows}, chosen))
        if chosen is None:
            return
        row = self.ledger[chosen]
        case = row["case"]
        event.update(CORRECTS=chosen, SUPERSEDES=row["head"])
        row["head"] = uid
        case["edits"].append(
            {
                "tick": turn,
                "old": q["old"],
                "fresh": q["fresh"],
                "nTargets": 1,
                "sameScope": True,
                "typed": True,
            }
        )
        case["reads"].extend([turn - 1, turn])
        assert versions(case)[-1] == (turn, q["fresh"])

    def read(self, k, known):
        return history(self.ledger, self.events, k, known)

    def state(self, key, valid, known):
        """Find the most recent effective day visible at the supplied report cutoff."""
        rows = [
            (r["day"], k)
            for k, r in self.ledger.items()
            if r["key"] == key and r["case"]["tick"] <= known and 0 < r["day"] <= valid
        ]
        if not rows:
            return None
        latest = max(rows)[0]
        group = [k for d, k in rows if d == latest]
        if len(group) != 1:
            return None
        return self.read(group[0], known)["value"]

    def evidence(self, k, known):
        row = self.ledger[k]
        if row["case"]["tick"] > known:
            return []
        return [row["source"]] + [
            e["source"]
            for e in self.events
            if e["CORRECTS"] == k and e["turn"] <= known
        ]
