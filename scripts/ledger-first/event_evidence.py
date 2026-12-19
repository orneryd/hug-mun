"""Conservative event hypotheses, independent of dates, questions and source keys."""

import itertools
import re

from independent_gate import features


def signature(text):
    """A source-only proposal. Missing anchors and recurring descriptions stay separate."""
    s = " ".join(text.casefold().replace("’", "'").split())
    if s.split().count("target") != 1 or re.search(
        r"\b(?:other|another|again|each|recurring|weekly|daily|monthly|annual|every|"
        r"first|last|second|next|different|new|instead|cancelled|canceled|not|never|"
        r"normally|usually|sometimes|twice|rescheduled|either|or)\b",
        s,
    ):
        return None
    before, after = s.split("target", 1)
    # A second clause cannot identify the subject of this date.
    if re.split(r"[,;.!?]|\b(?:and|but)\b", after)[0].strip():
        return None
    core = re.sub(r"\b(?:on|for|at)\s*$", "", before).strip()
    core = re.sub(r"^(?:please )?(?:remember|keep in mind|note|recall) that ", "", core)
    core = re.sub(r"^(i|we|they|you)(?:'ve| have) got ", r"\1 have ", core)
    core = re.sub(r"\bto (?:attend|go to|join)\s+(?=at |with |in )", "", core)
    core = re.sub(r"\b(?:a|an|the)\b", " ", core)
    core = " ".join(core.split())
    # Require an explicit subject plus a named association, object or place.
    if not re.match(r"^(?:i|we|they|you)\b", core) or not re.search(
        r"\b(?:at|with|in|for|of)\s+\w", core
    ):
        return None
    if len(content(core)) < 2:
        return None
    return core


SCAFFOLD = features(
    "plan planned planning schedule scheduled intended expected upcoming date time day target when will got have to on at with in for by of is was were am are from how did do my our their that"
)


def content(s):
    return [
        v
        for word in re.findall(r"[^\W_]+", s.casefold())
        for v in sorted(features(word) - SCAFFOLD)
    ]


def specific(ref, span):
    """Require all content and an ordered adjacent pair, beyond ordinary overlap."""
    words = content(ref)
    seen = content(span)
    return (
        len(set(words)) >= 2
        and set(words) <= set(seen)
        and bool(set(itertools.pairwise(words)) & set(itertools.pairwise(seen)))
    )


def identity(scope, uid, span):
    key = signature(span)
    return (scope, "description", key) if key else (scope, "mention", uid)


def retained(xs, focus):
    strong = {x["event"] for x in xs if x["fits"]} if focus else set()
    return [x for x in xs if not strong or x["event"] in strong]


def resolve(xs, group, focus, lead):
    ys = retained(xs, focus)
    keys = {(x["event"], x["role"], x["stamp"], 0 if group else x["uid"]) for x in ys}
    ids = [x["uid"] for x in ys]
    return [int(len(keys) == 1 and lead in ids), *ids]


def cited_origin(report, proposal, earlier):
    """A repeat can refer only to a named, already received source."""
    if not proposal or proposal["retained"] != "1":
        return report["id"]
    origin = proposal["proposed"]
    prior = earlier.get(origin)
    if (
        prior
        and int(prior["received"]) < int(report["received"])
        and re.search(
            r"\b(?:repeating|relaying|quoting|citing)\s+" + re.escape(origin) + r"\b",
            report["text"],
            re.IGNORECASE,
        )
    ):
        return origin
    return report["id"]
