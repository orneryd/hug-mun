"""Host evidence for the compiled semantic and provisional-link guards."""

import re

from clauses import tokens
from resolve_graph import NOISE, TAG

# Do not turn qualifications, changes, purposes or denials into levels.
VETO = re.compile(
    r"""[<>=~≤≥≈]|\b(?:
   (?:at\s+(?:most|least)|up\s+to|less\s+than|more\s+than|no\s+(?:more|less)|
      under|over|below|above|within|exceed\w*|minimum|maximum|lower|upper)|
   (?:roughly|approximately|approx|around|about|nearly|almost|estimated?|circa)|
   (?:threshold|target\w*|aim\w*|constraint\w*|goal\w*|plan\w*|require\w*|need\w*|
      forecast\w*|hope\w*|want\w*|intend\w*|recommend\w*|should|would|could|might|must|if)|
   (?:not|no|never|without|failed|incorrect|wrong|retract\w*|instead)|
   (?:improv\w*|increas\w*|decreas\w*|boost\w*|better|higher|lower|faster|slower|
      difference|divergence|gain\w*|loss|reduc\w*|rais\w*|dropp\w*|fell|grew|relative|versus|vs)
   )\b|n['’]t\b""",
    re.IGNORECASE | re.VERBOSE,
)
SEPARATE = re.compile(
    r"\b(another|unrelated|separate|different|other|second|third|replacement|replaced|former)\b",
    re.IGNORECASE,
)


def point(x):
    return {k: x[k] for k in ("scope", "source", "turn", "anchored")}


def identity(x, y):
    left, right = (tokens(z["phrase"]) - NOISE for z in (x, y))
    tags = [{t for t in words if TAG.fullmatch(t)} for words in (left, right)]
    repeated = x["phrase"] == y["phrase"]
    witness = (
        (repeated and x["specific"] and y["specific"])
        or len(left & right) >= 2
        or bool(tags[0] & tags[1])
    )
    split = (repeated and x["topic"] != y["topic"]) or bool(
        tags[0] and tags[1] and tags[0].isdisjoint(tags[1])
    )
    return witness, split


def request(obs, attr, menu, text, vote):
    role, choice = vote
    selected = menu.get(choice, [])
    witness, split = identity(obs, selected[-1]) if selected else (False, False)
    return {
        "current": point(obs),
        "history": [point(x) for x in selected],
        "role": role,
        "choice": choice,
        "index": choice if selected else "",
        "numeric": bool(
            attr["explicitValue"]
            and attr["source"] == obs["source"]
            and all(
                attr[k] and attr[k].casefold() in text.casefold()
                for k in ("field", "value", "unit")
            )
        ),
        "veto": bool(VETO.search(text)),
        "witness": witness,
        "separate": split or bool(SEPARATE.search(obs["phrase"])),
    }
