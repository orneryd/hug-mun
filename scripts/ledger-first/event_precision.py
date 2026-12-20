"""Keep the assertion independent from how precisely it can be located."""

import re

from claim_links import PAST, PLAN, RISK, within
from contradiction import canon
from neighbor_trial import proof
from qualifier_scope import QUESTION, bounds, free

NEAR = {"near", "by", "around", "beside", "outside", "past", "nearby"}
DIRECTION = {"to", "toward", "towards", "for", "from", "via"}
APPROX = {"around", "about", "roughly", "approximately", "circa", "near"}
DOUBT = r"\b(?:may|might|could|would|maybe|possibly|perhaps|probably|if|unless|assuming|whether|never|not|reportedly|allegedly|denied|unsure|uncertain|apparently|either|or|missed|skipped|cancelled|canceled|failed)\b|n['’]t\b"


def evidence(stated, occurred, time, place, full=False):
    # 0 absent, 1 approximate, 2 named day/site
    return {
        "asserted": bool(stated),
        "occurred": bool(occurred),
        "timeLinked": time > 0,
        "timeSharp": time == 2,
        "full": bool(full),
        "siteLinked": place > 0,
        "siteSharp": place == 2,
    }


def decide(e, ws=()):
    event = e["asserted"] and e["occurred"]
    return [
        event,
        event and e["timeLinked"] and e["timeSharp"] and e["full"],
        event and e["siteLinked"] and e["siteSharp"],
        event and e["timeLinked"] and e["siteLinked"] and any(w and all(w) for w in ws),
    ]


def verify(rows):
    for i in range(0, len(rows), 500):
        batch = rows[i : i + 500]
        assert proof("EventPrecision", batch) == [decide(*r) for r in batch]
    print(len(rows), "precision decisions matched Lean", flush=True)


def place_level(words, ids, lo, hi):
    if (
        not ids
        or ids != list(range(ids[0], ids[-1] + 1))
        or not (lo < ids[0] <= ids[-1] <= hi)
    ):
        return 0
    j = ids[0] - 1
    if j > lo and words[j - 1].lower() == "the":
        j -= 1
    prep = words[j - 1].lower() if j > lo else ""
    if prep in DIRECTION or "TARGET" in words[ids[0] - 1 : ids[-1]]:
        return 0
    if prep in NEAR:
        return 1
    return 2 if prep in {"at", "in", "on"} else 0


def inspect(words, c, code, model, reading, use_model):
    """Assess a local occurrence. Other time roles keep their existing checks."""
    _, _, lo, hi = bounds(words, c)
    t = words.index("TARGET")
    j = c["action"] - 1
    ids = code.get("place", [])
    place = place_level(words, ids, lo, hi)
    if not (
        c["role"] == "occurred"
        and within(c)
        and lo <= j < t < hi
        and c["predicate"] == j + 1
        and c["lo"] <= j + 1 <= t + 1 <= c["hi"] <= len(words)
        and code.get("action")
    ):
        return evidence(False, False, 0, 0)
    w = [x.casefold() for x in words]
    verb = w[j]
    aligned = canon(verb) == canon(w[code["action"][0] - 1])
    text = " ".join(w[lo:hi])
    approx = t > lo and w[t - 1] in APPROX
    alt = t + 1 < hi and w[t + 1] in {"or", "ish", "approximately", "roughly"}
    state = c["state"] == "stated" or (c["state"] == "uncertain" and approx)
    direct = bool(
        state
        and aligned
        and re.fullmatch(PAST, verb)
        and not re.match(QUESTION, text)
        and not re.search(f"{RISK}|{PLAN}|{DOUBT}", text)
        and "?" not in text
    )
    if use_model:
        direct = (
            direct
            and model.get("action") == "clear"
            and free(1, reading)
            and 1 <= model["lo"] <= j + 1 <= model["hi"]
        )
    simple = not any(x in ("and", "but", "then", "other", ";") for x in w[j + 1 : t])
    local = bool(simple and j + 1 < t and c["cue"] == t and w[t - 1] in {"on", "at"})
    if use_model:
        local = (
            local
            and model.get("date") == "clear"
            and free(2, reading)
            and model["hi"] >= t + 1
        )
    time = 1 if simple and (approx or alt) else 2 if local else 0
    if place and (
        ids[0] <= j + 1
        or any(x in {"and", "but", "then"} for x in w[j + 1 : ids[0] - 1])
    ):
        place = 0
    return evidence(direct, True, time, place)
