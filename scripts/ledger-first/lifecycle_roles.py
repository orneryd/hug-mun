"""Reversible actor readings plus separate mention and object edges."""

import re

from compound_actions import parse_parts, resolve
from lifecycle import change, extract, propose, verify
from reader import digest

PERSON = r"[A-Z][a-z]{1,24}"
# Require an explicit introduction or a predicate with a named subject.
PAIR = rf"({PERSON})(?: and ({PERSON}|I))?"
NAMES = re.compile(
    rf"\b(?:I (?:met|called|invited|contacted|spoke with|talked to) |(?:friend|sister|brother|colleague|coworker|partner|manager|named) ){PAIR}(?=[.,! ]|$)|\b{PAIR}(?= (?:and I |called|told|suggested|asked|booked|scheduled|arranged|helped|sent|invited|recommended|picked|signed|paid|arrived|met|took|went|visited|joined|opened|agreed|offered|replied|explained|shared|mentioned)\b)"
)
SKIP = {
    "She",
    "He",
    "We",
    "They",
    "You",
    "The",
    "This",
    "That",
    "Then",
    "After",
    "Before",
    "Later",
    "When",
    "Today",
    "New",
    "My",
    "Last",
    "Her",
    "His",
    "Our",
    "On",
    "If",
    "Actually",
    "Yesterday",
    "Tomorrow",
    "March",
    "May",
    "April",
    "January",
    "February",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
    "It",
    "But",
    "First",
    "Just",
    "Next",
}
BOUNDARY = re.compile(
    r"\b(?:new topic|changing the subject|unrelated|different topic|switching topics)\b",
    re.IGNORECASE,
)
PRONOUN = re.compile(r"\b(she|he)\b", re.IGNORECASE)
REPORTED = re.compile(
    r"""["“”?]|\b(?:if|might|could|would|according to|said|reported|summary|correction)\b""",
    re.IGNORECASE,
)
SERVICE = re.compile(
    r"\bpaid for (?:the |a |my )?([a-z]+)(?: (?:of|on|for) (?:my |the |a )?([a-z]+(?: [a-z]+)?))?$",
    re.IGNORECASE,
)
MENTION = re.compile(
    r"\b(?:my|the|our|a) ([a-z]+(?: [a-z]+)?)(?= and |,|[.!]|$)", re.IGNORECASE
)
PERSON_LINK = re.compile(rf"By (she|he) I meant ({PERSON})", re.IGNORECASE)
ITEM_LINK = re.compile(
    r"The ([a-z]+) was for (?:my |the |a )?([a-z]+(?: [a-z]+)?)", re.IGNORECASE
)


def people(text):
    if REPORTED.search(text):
        return []
    return [
        name.lower()
        for m in NAMES.finditer(text)
        for name in m.groups()
        if name
        and name != "I"
        and name not in SKIP
        and not (m.end() < len(text) and re.match(r" [A-Z][a-z]", text[m.end() :]))
    ]


def prepare(previous, text):
    """Return a speculative view for parsing, never splice it into source evidence."""
    hits = list(PRONOUN.finditer(text))
    if len(hits) != 1 or REPORTED.search(text) or BOUNDARY.search(text):
        return None
    h = hits[0]
    mention = text[: h.start()].strip()
    candidates = []
    for turn, body in previous[-2:]:
        if BOUNDARY.search(body):
            candidates = []
        else:
            candidates.extend((turn, x) for x in people(body))
    local = people(mention)
    combined = [x for _, x in candidates] + local
    options = local if local else combined
    # Multiple mentions can be distinct people, even with identical spellings.
    query = {"names": options, "context": bool(options), "disputed": False}
    single = propose(query)
    rewrites = {}
    for policy, who in (
        ("raw", None),
        ("nearest", combined[-1] if combined else None),
        ("candidate", single),
    ):
        rewrites[policy] = (
            text[: h.start()] + who.capitalize() + text[h.end() :] if who else text
        )
    return {
        "span": [h.start(), h.end()],
        "raw": text,
        "previous": candidates,
        "people": local,
        "query": query,
        "rewrites": rewrites,
        "candidate": single,
        "nearest": combined[-1] if combined else None,
    }


def parsed_actor(info, arm):
    text = info["rewrites"][arm]
    lo = info["span"][0]
    events, _, _ = resolve(parse_parts("reading", 1, text, 0, len(text)), True)
    for e in events:
        a = e["actor"]
        if a["lo"] == lo and len(a["names"]) == 1:
            return a["names"][0]
    return ""


def preview(cal, turn, info):
    """Test a speculative reading against prior calendar state without writing it."""
    if not info or not info["candidate"] or any(e["turn"] >= turn for e in cal.events):
        return None
    edit = extract(info["rewrites"]["candidate"])
    if not edit or edit[0] == "book" or edit[1] != info["candidate"]:
        return None
    kind, actor, subject, when, old, value = edit
    return change(
        {
            "edit": {
                "scope": cal.scope,
                "kind": kind,
                "actor": actor,
                "subject": subject,
                "old": old,
                "value": value,
                "atDay": when,
                "tick": len(cal.events) + 1,
            },
            "rows": list(cal.live.values()),
        }
    )


class Roles:
    """Nodes are scoped to a particular mention. Edges record the source report."""

    def __init__(self, scope):
        self.scope = scope
        self.nodes = {}
        self.edges = []
        self.forms = []
        self.tests = []
        self.proposals = []

    def node(self, kind, label, turn, source):
        uid = digest([self.scope, kind, label, turn, source, len(self.nodes)])
        self.nodes[uid] = {"type": kind, "label": label, "turn": turn, "source": source}
        return uid

    def edge(self, a, kind, b, turn, source):
        self.edges.append(
            {"src": a, "rel": kind, "dst": b, "turn": turn, "source": source}
        )

    def add(self, turn, text, previous=()):
        body = text.strip().rstrip(".!")
        source = digest([self.scope, turn, text])
        corrected = body.lower().startswith("correction: ")
        message = body[len("Correction: ") :] if corrected else body
        p = PERSON_LINK.fullmatch(message)
        obj = ITEM_LINK.fullmatch(message)
        if p or obj:
            which = "payer" if p else "item"
            key = (p or obj)[1].lower()
            eligible = [
                g for g in self.forms if g["pronoun" if p else "service"] == key
            ]
            if len(eligible) == 1:
                self.link(eligible[0], which, (p or obj)[2], turn, source, corrected)
            return
        if REPORTED.search(body):
            return
        paid = SERVICE.search(body)
        if not paid:
            return
        info = prepare(previous, body)
        if info is None:
            return
        start, end = info["span"]
        if not re.fullmatch(r"\s*", body[end : paid.start()]) or end > paid.start():
            return
        role = body[start:end].lower()
        prefix = body[:start].strip()
        prefix = re.sub(r"\s+and$", "", prefix)
        names = info["query"]["names"]
        things = [m[1].lower().replace(" ", "_") for m in MENTION.finditer(prefix)]
        if not prefix and previous and not BOUNDARY.search(previous[-1][1]):
            things = [
                m[1].lower().replace(" ", "_")
                for m in MENTION.finditer(previous[-1][1])
            ]
        payment = self.node("Event", "paid", turn, source)
        mention = self.node("Reference", role, turn, source)
        work = self.node("Activity", paid[1].lower(), turn, source)
        self.edge(payment, "PAYER", mention, turn, source)
        self.edge(payment, "PAID_FOR", work, turn, source)
        g = {
            "pronoun": role,
            "service": paid[1].lower(),
            "turn": turn,
            "payment": payment,
            "payer": mention,
            "item": work,
            "targets": {"payer": [], "item": []},
            "changes": [],
        }
        for field, labels in (("payer", names), ("item", things)):
            for label in labels:
                node_turn, node_source = turn, source
                if field == "payer" and not info["people"]:
                    node_turn = next(t for t, x in info["previous"] if x == label)
                    node_source = digest(
                        [self.scope, node_turn, dict(previous)[node_turn]]
                    )
                elif field == "item" and not prefix:
                    node_turn = previous[-1][0]
                    node_source = digest([self.scope, node_turn, previous[-1][1]])
                target = self.node(
                    "Person" if field == "payer" else "Object",
                    label,
                    node_turn,
                    node_source,
                )
                g["targets"][field].append(target)
                self.edge(
                    g[field],
                    "MAY_REFER_TO" if field == "payer" else "POSSIBLY_ABOUT",
                    target,
                    turn,
                    source,
                )
        # Bind only the explicit pickup subject and theme, independently of payment.
        actions, _, _ = resolve(parse_parts(self.scope, turn, body, 0, len(body)), True)
        if (
            actions
            and actions[0]["verb"] == "picked"
            and actions[0]["allowed"]
            and re.match(r"picked up ", body[actions[0]["lo"] :], re.IGNORECASE)
        ):
            participants = actions[0]["actor"]["names"]
            if (
                len(participants) > 1
                and [x for x in participants if x != "i"] == info["people"] == names
            ):
                pickup = self.node("Event", "picked up", turn, source)
                group = self.node("Group", "pickup participants", turn, source)
                self.edge(pickup, "ACTOR", group, turn, source)
                for target in g["targets"]["payer"]:
                    self.edge(group, "MEMBER", target, turn, source)
                if "i" in participants:
                    self.edge(
                        group,
                        "MEMBER",
                        self.node("Speaker", "i", turn, source),
                        turn,
                        source,
                    )
                for item in g["targets"]["item"]:
                    self.edge(pickup, "THEME", item, turn, source)
        self.forms.append(g)
        if paid[2]:
            self.link(g, "item", paid[2], turn, source, False)

    def labels(self, g, field):
        return [self.nodes[k]["label"] for k in g["targets"][field]]

    def link(self, g, field, name, turn, source, correction):
        name = name.lower().replace(" ", "_")
        names = self.labels(g, field)
        old = [x for x in g["changes"] if x["role"] == field and x["accepted"]]
        prior = old[-1] if old else None
        request = {
            "candidates": names,
            "target": name,
            "scopeOK": turn >= g["turn"],
            "roleOK": all(
                self.nodes[k]["type"] == ("Person" if field == "payer" else "Object")
                for k in g["targets"][field]
            ),
            "explicit": not prior or correction or prior["name"] == name,
        }
        self.tests.append(request)
        accepted = verify(request)
        change = self.node(
            "Correction" if correction else "Clarification", name, turn, source
        )
        self.edge(change, "ADDRESSES", g[field], turn, source)
        if accepted:
            target = g["targets"][field][names.index(name)]
            self.edge(
                change,
                "IDENTIFIES" if field == "payer" else "ABOUT",
                target,
                turn,
                source,
            )
            if prior:
                self.edge(change, "SUPERSEDES", prior["id"], turn, source)
        g["changes"].append(
            {
                "turn": turn,
                "role": field,
                "name": name,
                "id": change,
                "accepted": bool(accepted),
            }
        )

    def read(self, g, field, cut):
        if cut < g["turn"]:
            return "-", "-"
        changes = [x for x in g["changes"] if x["turn"] <= cut and x["role"] == field]
        last = changes[-1] if changes else None
        query = {
            "names": self.labels(g, field),
            "context": True,
            "disputed": bool(last and not last["accepted"]),
        }
        self.proposals.append(query)
        if last and last["accepted"]:
            return last["name"], "explicit"
        guess = propose(query)
        return (
            (guess, "provisional")
            if guess
            else ("-", "disputed" if last else "unknown")
        )
