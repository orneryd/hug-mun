"""Compare independent plate and location extractions with the registered fictional anchors."""

import re

from agreement_routes import possible, shortest
from clauses import csv_rows
from comparable import corroborate, literal
from measure import save
from neighbor_trial import proof
from reader import digest
from reconstruct_luna import inputs
from specialist_extract import fictional


def tag(words, code):
    result = ["?"] * 5
    ids = literal(words, code, "identifier")
    starts = code.get("starts", [])
    if code.get("uncertain", True) or len(ids) != len(starts):
        return "?????"
    for frag, pos in zip(ids, starts, strict=True):
        if not pos or pos + len(frag) > 6 or not re.fullmatch(r"[a-z0-9]+", frag):
            return "?????"
        for i, c in enumerate(frag.upper(), pos - 1):
            if result[i] not in ("?", c):
                return "?????"
            result[i] = c
    return "".join(result)


def intersect(a, b, checks):
    def code(c):
        return 0 if c == "?" else ord(c)

    value = ""
    for x, y in zip(a, b, strict=True):
        checks.append([code(x), code(y)])
        v = corroborate(*checks[-1])
        value += chr(v) if v else "?"
    return value


def comparison(words, data, places, previous, location, checks):
    c = data.get("a", {})
    fresh = tag(words, c)
    site = places.get(" ".join(literal(words, c, "place")), "")
    return [
        ("checked", previous, location),
        ("luna", fresh, site),
        ("agree", intersect(previous, fresh, checks), site if site == location else ""),
    ]


def police(s, notes, readings, out, *, policy=comparison):
    reports, spec = fictional(notes / "temporal-agreement")
    anchors = spec["anchors"]
    dist = shortest(spec["minimum_minutes_undirected"])
    places = {k.casefold(): v for k, v in spec["places"].items()}
    last = max([a[-1] for a in anchors] + [int(r["received"]) for r in reports])
    raw = {
        r["id"]: r
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    old = {
        (r["report"], r["cut"]): r
        for r in csv_rows(notes / "temporal-contradiction/results/sightings.csv")
        if r["arm"] == "checked"
    }
    tags = {
        (r["report"], r["arm"]): r
        for r in csv_rows(notes / "temporal-actions/results/routes.csv")
    }
    rows, checks, cases = [], [], []
    for key, words in inputs(s, notes):
        if key[0] == "beam":
            break
        if key[0] != "fiction":
            continue
        rid = key[1]
        data = readings["fiction", digest(words)]
        r = raw[rid]
        assert int(r["received"]) == int(
            next(x["received"] for x in reports if x["id"] == rid)
        )
        for label, cut in [("arrival", int(r["received"])), ("final", last)]:
            previous = tags[rid, label]["checked"]
            for arm, pattern, loc in policy(
                words, data, places, previous, r["place"], checks
            ):
                obs = {
                    "pattern": pattern,
                    "place": loc,
                    "minute": int(r["minute"]),
                    "received": int(r["received"]),
                }
                ids = possible(obs, anchors, dist, cut, True)
                missing = ids is None
                pool = [int(v[1:]) for v in ids or []]
                assert len(pool) <= 3
                cases.append([missing, pool])
                reason = (
                    "unknown"
                    if missing
                    else "conflict"
                    if not pool
                    else "ambiguous"
                    if len(pool) > 1
                    else "accepted"
                )
                answer = pool[0] if reason == "accepted" else 0
                options = " ".join(map(str, pool))
                if arm == "checked":
                    ref = old[rid, label]
                    assert (str(answer), reason, options) == (
                        ref["answer"],
                        ref["reason"],
                        ref["options"] if not missing else "",
                    )
                rows.append(
                    {
                        "report": rid,
                        "cut": label,
                        "arm": arm,
                        "place": loc,
                        "pattern": pattern,
                        "options": options,
                        "reason": reason,
                        "answer": answer,
                    }
                )
    assert len(rows) == 120 and proof("ReportChoice", cases) == [
        r["answer"] for r in rows
    ]
    save(out / "sightings.csv", rows)
    return checks
