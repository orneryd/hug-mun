"""Separate exploratory check of a fragment's literal form and context."""

import re
import sys
from functools import partial
from pathlib import Path

from claim_links import verify
from claim_links_luna import read
from claim_links_reports import plate, policy
from comparable_reports import police
from measure import save, sha
from neighbor_trial import proof


def filter_pieces(words, c, previous, checks):
    if not c:
        return {}
    result = c.copy()
    for name in ("first", "second"):
        x = c[name]
        i, p = x["token"], x["start"]
        if not i or not p or not x["clear"]:
            continue
        token = words[i - 1]
        local = " ".join(words[max(0, i - 6) : i + 5]).casefold()
        conditions = {
            "literal": bool(re.fullmatch("[A-Z0-9]{1,5}", token)),
            "outside": not (c["lo"] <= i <= c["hi"] or c["toLo"] <= i <= c["toHi"]),
            "context": bool(
                re.search(
                    r"\b(?:plate|tag|prefix|suffix|starts?|started|ends?|ending|last|first|second|symbol|characters?|beginning|digits?)\b",
                    local,
                )
            ),
            "fits": p + len(token) <= 6
            and all(previous[j] in ("?", t) for j, t in enumerate(token, p - 1)),
        }
        checks.append(conditions)
        if not all(conditions.values()):
            result[name] = x | {"clear": False}
    return result


def revised(words, data, places, previous, location, checks, *, tests):
    alone = filter_pieces(words, data, "?????", tests)
    kept = filter_pieces(words, data, previous, tests)
    rows = policy(words, kept, places, previous, location, checks)
    rows[1] = ("fresh", plate(words, alone), rows[1][2])
    return rows


def run(s, notes, lab):
    out = lab / "fragment"
    out.mkdir()
    tests = []
    checks = police(s, notes, read(s, notes), out, policy=partial(revised, tests=tests))
    verify([], checks)
    assert proof("PlateWord", tests) == [all(x.values()) for x in tests]
    print(len(tests), "fragment tests matched Lean")
    save(
        out / "frozen.csv",
        [{"file": "sightings.csv", "sha256": sha(out / "sightings.csv")}],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
