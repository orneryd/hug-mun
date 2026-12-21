"""Observations from authorized, already bound records. No action labels or text features."""

import numpy as np

FIELDS = "bias incomplete missing bad_bounds orphan multiple exclusive intersects cycle positive".split()


def observe(req, rows):
    order = req["rule"] == "strict_order"
    evidence = [
        r
        for r in rows
        if r["scope"] == req["scope"]
        and r["predicate"] == req["predicate"]
        and r["recorded"] <= req["known"]
        and (order or r["subject"] == req["subject"])
    ]
    byid = {r["id"]: r for r in evidence}
    active = []
    missing = bad = orphan = False
    removed = set()
    for r in evidence:
        if (
            r["mode"] not in ("assert", "deny")
            or any(
                not r[k] for k in ["document", "address", "quote", "subject", "object"]
            )
            or None in (r["since"], r["until"])
        ):
            missing = True
            continue
        bad |= r["since"] >= r["until"]
        if r["since"] <= req["at"] < r["until"]:
            active.append(r)
            if r["replaces"]:
                p = byid.get(r["replaces"])
                if p and p["subject"] == r["subject"] and p["recorded"] < r["recorded"]:
                    removed.add(p["id"])
                else:
                    orphan = True
    pos, neg = set(), set()
    for r in active:
        if r["id"] not in removed:
            (pos if r["mode"] == "assert" else neg).add((r["subject"], r["object"]))
    paths = pos.copy()
    if order:
        # Bounded transitive closure for the small, complete slices used in the pilot.
        for mid in sorted({x for pair in pos for x in pair}):
            left = [x for x, y in paths if y == mid]
            right = [y for x, y in paths if x == mid]
            paths.update((x, y) for x in left for y in right)
    return dict(
        zip(
            FIELDS,
            map(
                int,
                [
                    True,
                    req["complete"] is not True
                    or len(byid) != len(evidence)
                    or not all(byid),
                    missing,
                    bad,
                    orphan,
                    len(pos) > 1,
                    req["rule"] == "one",
                    bool(neg & paths),
                    order and any(x == y for x, y in paths),
                    (req["subject"], req["target"]) in paths if order else bool(pos),
                ],
            ),
            strict=True,
        )
    )


def pack(w, bits):
    if bits == 8:
        return w.astype("i1").tobytes()
    codes = ((w + 1) // 2 if bits == 1 else w + 1).flatten()
    return np.packbits(
        ((codes[:, None] >> np.arange(bits)) & 1).astype("u1"), bitorder="little"
    ).tobytes()


def unpack(path, bits):
    raw = path.read_bytes()
    if len(raw) != (len(FIELDS) * 4 * bits + 7) // 8:
        raise ValueError("length")
    if bits == 8:
        return np.frombuffer(raw, "i1").reshape(-1, 4).astype("i4")
    codes = np.unpackbits(np.frombuffer(raw, "u1"), bitorder="little").reshape(
        -1, bits
    ) @ (1 << np.arange(bits))
    if bits == 2 and max(codes) > 2:
        raise ValueError("bad trit")
    return (codes * (2 if bits == 1 else 1) - 1).reshape(-1, 4)


def choose(obs, w):
    scores = np.array([obs[k] for k in FIELDS]) @ w
    return "ABCD"[scores.argmax()] if sum(scores == scores.max()) == 1 else "?"
