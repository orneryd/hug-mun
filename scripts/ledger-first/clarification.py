"""A field update is a versioned claim by the same origin, never another vote."""

import re

from neighbor_trial import proof

REJECT, FILL, REPEAT, DISPUTE, CORRECT = range(5)


def apply(p):
    ok = (
        p["owner"] == p["author"] != 0
        and p["key"] == p["target"] != 0
        and p["version"] == p["parent"] != 0
        and p["prior"] < p["received"] <= p["cutoff"]
        and p["direct"]
        and p["unique"]
        and p["detail"] != 0
    )
    old, detail = p["old"], p["detail"]
    log = [[p["owner"], old]]
    if not ok:
        return [REJECT, old, log]
    log.append([p["owner"], detail])
    if not old:
        return [FILL, detail, log]
    if old == detail:
        return [REPEAT, old, log]
    return [CORRECT, detail, log] if p["correction"] else [DISPUTE, 0, log]


def verify(rows):
    for i in range(0, len(rows), 500):
        batch = rows[i : i + 500]
        assert proof("Clarification", batch) == list(map(apply, batch))
    print(len(rows), "patches matched Lean", flush=True)


def marker(words):
    part = next(t for t in re.split(r"[.!?;]", " ".join(words)) if "TARGET" in t)
    return bool(re.search(r"\b(?:the|that|this) same \w+", part, re.IGNORECASE))


def anchored(a, b, words, predecessors):
    return bool(
        a["identifier"] & b["identifier"]
        or a["order"] & b["order"]
        or (predecessors == 1 and marker(words))
    )


def controls(tests):
    base = {
        "owner": 1,
        "author": 1,
        "key": 2,
        "target": 2,
        "version": 1,
        "parent": 1,
        "prior": 4,
        "received": 6,
        "cutoff": 6,
        "direct": True,
        "unique": True,
        "correction": False,
        "old": 0,
        "detail": 3,
    }
    rows = []

    def check(label, change, status, value):
        p = base | change
        tests.append(p)
        code, result, history = apply(p)
        assert [code, result] == [status, value]
        assert history[0] == [p["owner"], p["old"]]
        assert len(history) == 1 + (code != REJECT)
        assert len({owner for owner, _ in history}) == 1
        rows.append(
            {"case": label, "status": code, "value": result, "versions": len(history)}
        )
        return result

    saved = check("missing field", {}, FILL, 3)
    for label, change in [
        ("before arrival", {"cutoff": 5}),
        ("same turn", {"received": 4}),
        ("wrong speaker", {"author": 2}),
        ("unknown", {"author": 0, "owner": 0}),
        ("quotation", {"direct": False}),
        ("different visit", {"target": 3}),
        ("ambiguous pronoun", {"unique": False}),
        ("no information", {"detail": 0}),
        ("no key", {"key": 0, "target": 0}),
        ("no live version", {"version": 0, "parent": 0}),
    ]:
        check(label, change, REJECT, 0)
    base.update(old=saved, prior=6, received=9, cutoff=9, parent=2, version=2)
    check("same again", {}, REPEAT, 3)
    check("conflicting date", {"detail": 4}, DISPUTE, 0)
    check("stale correction", {"detail": 4, "parent": 1, "correction": True}, REJECT, 3)
    check(
        "untrusted correction",
        {"author": 3, "detail": 4, "correction": True},
        REJECT,
        3,
    )
    fixed = check("targeted correction", {"detail": 4, "correction": True}, CORRECT, 4)
    base.update(old=fixed, prior=9, received=12, cutoff=12, version=3)
    check("replayed old version", {"correction": True}, REJECT, 4)
    return rows


def verify_groups(groups, rows, baseline, arms):
    pools = {}
    for r in rows:
        if int(r["compete"]):
            pools.setdefault((r["name"], r["side"]), []).append(
                {
                    "compatible": bool(int(r["day_match"])),
                    **{k: bool(int(r[k])) for k in ("grounded", "same", "anchor")},
                }
            )
    tests = []
    expected = []
    for r, b in zip(groups, baseline, strict=True):
        assert all(r[k] == b[k] for k in ("name", "side", "arm", "ambiguous"))
        tests.append(
            {
                "mode": arms.index(r["arm"]),
                "count": int(b["options"]) if int(r["ambiguous"]) else 0,
                "pairs": pools.get((r["name"], r["side"]), []),
            }
        )
        expected.append(bool(int(r["merged"])))
    yes = {"compatible": True, "same": True, "grounded": True, "anchor": True}
    for mode in (1, 2, 3):
        for count, pairs, ok in [
            (2, [yes], True),
            (3, [yes], False),
            (3, [yes] * 3, True),
            (2, [yes | {"compatible": False}], False),
            (2, [yes | {"grounded": False}], False),
            (2, [yes | {"same": False}], mode == 1),
            (2, [yes | {"anchor": False}], mode < 3),
        ]:
            tests.append({"mode": mode, "count": count, "pairs": pairs})
            expected.append(ok)
    assert proof("ClarificationGroups", tests) == expected
    print(len(tests), "groups matched Lean", flush=True)
