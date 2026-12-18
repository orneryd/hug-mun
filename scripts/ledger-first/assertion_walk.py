"""Connect source-identified occurrences only after independent resolution."""

import re

from axes_trial import excerpt
from fields_ingest import HEAD, parse, stem
from independent_gate import accepts, resolve
from temporal_packets import LIMIT


def point(x):
    return {"key": x["key"], "pos": x["pos"]}


def link(a, b):
    local = b.get("parent") == a["key"]
    support = bool(
        a["scope"] == b["scope"]
        and a["occurred"]
        and b["occurred"]
        and (
            (
                local
                and a["root"] == b["root"]
                and a["turn"] == b["turn"]
                and b["delta"] == b["pos"] - a["pos"]
            )
            or (not local and a["ordinal"] and b["ordinal"] and a["root"] != b["root"])
        )
    )
    return {
        "scope": a["scope"],
        "src": point(a),
        "dst": point(b),
        "days": max(0, b["pos"] - a["pos"]),
        "supported": support,
    }


def route(a, b, nodes):
    if not (a and b) or a["pos"] >= b["pos"]:
        return []
    if a["root"] != b["root"]:
        if not (a["ordinal"] and b["ordinal"]):
            return []
        return [link(a, b)]
    path = []
    while b["key"] != a["key"]:
        parent = nodes.get(b.get("parent"))
        if not parent or parent["pos"] >= b["pos"]:
            return []
        path.append(link(parent, b))
        b = parent
    return path[::-1]


def evaluate(t):
    a, b = t["a"], t["b"]
    p, q = t["start"], t["stop"]
    if not (
        accepts(a)
        and accepts(b)
        and a["occurred"]
        and b["occurred"]
        and a["scope"] == b["scope"]
        and t["loA"] < t["hiA"]
        and t["loB"] < t["hiB"]
        and (
            a["turn"] != b["turn"]
            or (not t["across"] and (t["hiA"] <= t["loB"] or t["hiB"] <= t["loA"]))
        )
        and p["key"] != q["key"]
        and p["pos"] < q["pos"]
        and (
            (a["ordinal"] == b["ordinal"] == 0)
            or (0 < a["ordinal"] == p["pos"] and b["ordinal"] == q["pos"])
        )
    ):
        return None
    total = 0
    for e in t["path"]:
        if not (
            e["supported"]
            and e["scope"] == a["scope"]
            and e["src"] == p
            and e["days"] > 0
            and p["pos"] + e["days"] == e["dst"]["pos"]
        ):
            return None
        p = e["dst"]
        total += e["days"]
    return total if p == q else None


def trial(left, right, nodes, across=False):
    (a, x), (b, y) = left, right
    dummy = {"key": "", "pos": 0, "lo": 0, "hi": 0}
    return {
        "a": a,
        "b": b,
        "start": point(x or dummy),
        "stop": point(y or dummy),
        "loA": (x or dummy)["lo"],
        "hiA": (x or dummy)["hi"],
        "loB": (y or dummy)["lo"],
        "hiB": (y or dummy)["hi"],
        "across": across,
        "path": route(x, y, nodes),
    }


def antecedent(ref, x, source):
    """Require a unique possessive apposition for a differing personal pronoun."""
    requested = parse(ref)["object"]
    m = HEAD.match(x["quote"])
    if (
        not requested
        or not m
        or not re.match(r"^\s*(?:her|him|them)\b", m["tail"], re.IGNORECASE)
    ):
        return True
    prefix = re.split(r"[.?!;\n]", source[x["turn"]][: x["lo"]])[-1]
    roles = list(re.finditer(r"\b(?:my|our)\s+([a-z]+),\s+([A-Z][a-z]+)\b", prefix))
    if len(roles) != 1 or stem(roles[0][1]) != requested:
        return False
    other = prefix[: roles[0].start()] + prefix[roles[0].end() :]
    return not re.search(r"\b(?:my|our|her|him|them|[A-Z][a-z]+)\b", other)


def select(scope, refs, ranks, index, mode, *, eligible=True, source=None):
    view = {
        k: [v for v in index.get(k, []) if mode == "linked" or v["method"] == "direct"]
        for k in set(ranks[0] + ranks[1])
    }
    picks = []
    for ref, ids in zip(refs, ranks, strict=True):
        info, x = resolve(scope, ref, ids, view, True)
        if accepts(info):
            # A different matching assertion on the same day is still a rival.
            reduced = {k: [v for v in view[k] if v is not x] for k in ids}
            if eligible:
                rival = any(
                    accepts(resolve(scope, ref, [k], {k: [v]}, True)[0])
                    for k in ids
                    for v in reduced[k]
                )
            else:
                other, _ = resolve(scope, ref, ids, reduced, True)
                rival = accepts(other) or other["ambiguous"]
            if rival:
                info = info | {"ambiguous": True}
            if source is not None and not antecedent(ref, x, source):
                info = info | {"identity": False}
        picks.append((info, x))
    nodes = {v["key"]: v for group in view.values() for v in group}
    return trial(*picks, nodes, mode == "turns"), picks


def insert(base, picks, days):
    if not days or not re.search(r"\bhow many days\b", base["question"], re.IGNORECASE):
        return base
    label = "Elapsed days from the first event to the second"
    hint = f"{label} (check against T{picks[0][1]['turn']} and T{picks[1][1]['turn']}): {days}.\n"
    text = base["evidence"]
    if len(hint + text) > LIMIT:
        return base
    for _, x in picks:
        if any(q not in excerpt(text, x["turn"]) for _, q in x["sources"]):
            return base
    return base | {"evidence": hint + text}


def given(x):
    # Supplied identities for arithmetic controls only.
    return (
        {
            "scope": x["scope"],
            "turn": x["turn"],
            "ordinal": x["ordinal"],
            "hits": 2,
            "wanted": 2,
            "grounded": True,
            "identity": True,
            "compatible": True,
            "ambiguous": False,
            "occurred": x["occurred"],
        },
        x,
    )
