"""Ground the observation site and visible plate pieces independently."""

import re


def site(words, c, places):
    if not c or not c["siteCertain"] or c["relay"]:
        return ""
    lo, hi = c["lo"], c["hi"]
    if not 1 <= lo <= hi <= len(words):
        return ""
    if c["toLo"] and not (hi < c["toLo"] or c["toHi"] < lo):
        return ""
    if lo > 1 and words[lo - 2].lower() in ("toward", "towards", "to", "for"):
        return ""
    return places.get(" ".join(words[lo - 1 : hi]).casefold(), "")


def plate(words, c):
    result = ["?"] * 5
    if not c or c["relay"]:
        return "?????"
    for name in ("first", "second"):
        x = c[name]
        i, pos = x["token"], x["start"]
        if not i or not pos or not x["clear"]:
            continue
        text = words[i - 1].upper()
        if pos + len(text) > 6 or not re.fullmatch("[A-Z0-9]+", text):
            continue
        local = " ".join(words[max(0, i - 7) : i + 6]).casefold()
        if re.search(
            r"\b(?:glare|maybe|possibly|unsure|uncertain|unclear|looked like|could have)\b",
            local,
        ):
            continue
        for j, symbol in enumerate(text, pos - 1):
            if result[j] not in ("?", symbol):
                return "?????"
            result[j] = symbol
    return "".join(result)


def policy(words, data, places, previous, location, checks):
    def fill(a, b, absent):
        checks.append([0 if s == absent else ord(s) for s in (a, b)])
        return b if a == absent else a

    new = plate(words, data)
    loc = site(words, data, places)
    merged = "".join(fill(x, y, "?") for x, y in zip(previous, new, strict=True))
    return [
        ("checked", previous, location),
        ("fresh", new, loc),
        ("supplement", merged, fill(location, loc, "")),
    ]
