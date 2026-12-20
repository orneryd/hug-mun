"""Intersect compatible observations without using previous conclusions as evidence."""

from measure import save
from neighbor_trial import proof


def report(origin, ids, *, direct=True, active=True, linked=True, different=True):
    return {
        "origin": origin,
        "direct": direct,
        "active": active,
        "linked": linked,
        "different": different,
        "ids": sorted(set(ids)),
    }


def usable(base, r):
    return (
        base["direct"]
        and base["active"]
        and base["origin"] != 0
        and r["origin"] not in (0, base["origin"])
        and all(r[k] for k in ("direct", "active", "linked", "different"))
    )


def intersect(base, peers):
    flags = [usable(base, p) for p in peers]
    remaining = set(base["ids"])
    for ok, p in zip(flags, peers, strict=True):
        if ok:
            remaining.intersection_update(p["ids"])
    return [flags, sorted(remaining)]


def permitted(x):
    return x["author"] != 0 and x["owner"] == x["author"] and x["earlier"] and x["live"]


def verify(tests, updates):
    for i in range(0, max(len(tests), len(updates)), 400):
        p, u = tests[i : i + 400], updates[i : i + 400]
        assert proof("OriginIntersection", {"pools": p, "updates": u}) == [
            [intersect(*x) for x in p],
            [permitted(x) for x in u],
        ]
    print(
        len(tests),
        "intersections and",
        len(updates),
        "revision checks matched Lean",
        flush=True,
    )


def snapshot(events, cut, updates):
    """Replay an append-only log. Supersession addresses one prior active original."""
    ledger = {}
    for tick, (author, kind, ids, ref) in enumerate(events, 1):
        if tick > cut:
            break
        active = True
        if kind in {"withdraw", "correct"}:
            old = ledger.get(ref)
            check = {
                "author": author,
                "owner": old["origin"] if old else 0,
                "earlier": 0 < ref < tick,
                "live": bool(old and old["active"] and old["direct"]),
            }
            updates.append(check)
            if not permitted(check):
                continue
            old["active"] = False
            active = kind == "correct"
        ledger[tick] = report(
            author,
            ids,
            direct=kind in {"direct", "correct"},
            active=active,
            linked=kind != "unrelated",
            different=kind != "copy",
        )
    return ledger


def controls(out, tests, updates):
    rows = []
    a = (1, "direct", [1, 2, 3], 0)
    b = (2, "direct", [2, 3, 4], 0)
    c = (3, "direct", [1, 2, 4], 0)
    # Three individually ambiguous sets. No single peer settles the target.
    story = [
        a,
        b,
        c,
        (3, "withdraw", [], 3),
        (4, "direct", [1, 2], 0),
        (2, "correct", [1, 3], 2),
        (4, "withdraw", [], 5),
    ]

    def case(name, log, cut, expected):
        ledger = snapshot(log, cut, updates)
        base = ledger[1]
        peers = [p for k, p in ledger.items() if k != 1]
        tests.append([base, peers])
        used, ids = intersect(base, peers)
        assert ids == expected, (name, cut, ids)
        rows.append(
            {
                "case": name,
                "cut": cut,
                "origins": len(
                    {p["origin"] for p, ok in zip(peers, used, strict=True) if ok}
                ),
                "remaining": " ".join(map(str, ids)),
                "answer": ids[0] if len(ids) == 1 else 0,
            }
        )

    for cut, expected in enumerate(
        ([1, 2, 3], [2, 3], [2], [2, 3], [2], [1], [1, 3]), 1
    ):
        case("history", story, cut, expected)
    for name, extra, expected in [
        ("quotation", (3, "quote", [2], 0), [2, 3]),
        ("summary", (3, "summary", [2], 0), [2, 3]),
        ("copy", (3, "copy", [2], 0), [2, 3]),
        ("same", (1, "direct", [2], 0), [2, 3]),
        ("unknown", (0, "direct", [2], 0), [2, 3]),
        ("unrelated", (3, "unrelated", [2], 0), [2, 3]),
        ("wrong_author", (4, "correct", [1], 2), [2, 3]),
        ("future", (2, "correct", [1], 4), [2, 3]),
        ("contradiction", (3, "direct", [1], 0), []),
        ("repetition", b, [2, 3]),
    ]:
        case(name, [a, b, extra], 3, expected)
    case("expired", story[:4] + [(3, "correct", [2], 3)], 5, [2, 3])
    case(
        "surviving_support",
        story[:3] + [(4, "direct", [2], 0), (3, "withdraw", [], 3)],
        5,
        [2],
    )
    save(out / "histories.csv", rows)
