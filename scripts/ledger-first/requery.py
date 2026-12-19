"""A bounded second lookup. A retrieval lead supplies no authority to answer."""

from collections import Counter
from dataclasses import dataclass
from math import log

from attach_infer import contexts as windows
from independent_search import terms
from neighbor_trial import proof
from qualified_rules import eligible, mention
from reader import digest


def safe(row):
    first, after, locked, leads = (
        row[k] for k in ("before", "after", "locked", "leads")
    )
    return bool(
        row["scope"]
        and len(set(after)) == len(after) <= len(first) <= 24
        and len(row["sizes"]) == len(after)
        and sum(row["sizes"]) <= row["budget"] <= 16000
        and set(locked) <= set(first) & set(after)
        and set(after) <= set(first) | {x["uid"] for x in leads}
        and all(
            x["scope"] == row["scope"]
            and 0 <= x["side"] < 2
            and x["seed"] in locked
            and x["shared"] > 0
            and x["uid"] not in first
            and x["uid"] in after
            for x in leads
        )
        and len(leads) <= 4
        and all(sum(x["side"] == s for x in leads) <= 2 for s in (0, 1))
    )


def permit(r):
    return bool(
        r["target"] != r["witness"]
        and r["received"] <= r["cut"]
        and not r["relay"]
        and r["symbols"] >= 2
        and r["uniqueTag"]
        and r["feasible"]
    )


def assign(before, kept):
    return kept[0] if len(kept) == 1 and kept[0] in before else None


def verify(packs, reports, choices):
    payload = {"packs": packs, "reports": reports, "choices": choices}
    assert proof("Requery", payload) == [
        [safe(p) for p in packs],
        [permit(r) for r in reports],
        [assign(*q) for q in choices],
    ]
    print(
        len(packs),
        "contexts",
        len(reports),
        "witness checks",
        len(choices),
        "vehicle decisions matched Lean",
        flush=True,
    )


def cost(t, text):
    return len(f"[Turn {t}] {text}\n")


@dataclass
class Window:
    uid: int
    turn: int
    words: list
    desc: set
    src: dict


def index(scope, docs, known):
    freq = Counter()
    bank = {}
    for t, text in docs.items():
        freq.update(terms(text).keys())
        for stamp, ws in windows(text):
            uid = known.get((scope, t, *stamp), 0)
            if not uid:
                uid = 100000 + len(bank)
            assert uid not in bank
            j = ws.index("TARGET")
            local = " ".join(ws[max(0, j - 16) : j] + ws[j + 1 : j + 9])
            desc = set(terms(local.replace("OTHER", "")))
            src = mention(scope, t, *stamp[-3:], ws)
            bank[uid] = Window(uid, t, ws, desc, src)
    weights = {w: log((len(docs) + 1) / (f + 0.5)) for w, f in freq.items()}
    return bank, weights


def seeds(before, selected, queries, docs, bank, weights):
    result = {}
    for side, q in queries.items():
        if not q:
            continue
        uid = int(selected[side + "_slot"]) // 2
        if uid:
            win = bank[uid]
            assert win.turn == int(selected[side]) and win.turn in before
            t, near, src = win.turn, win.desc, win.src
        else:
            # No selected date. Anchor to the most distinctive matching first-pass passage.
            def match(turn, q=q):
                return sum(
                    weights.get(w, 0) for w in sorted(q & terms(docs[turn]).keys())
                )

            t = max(before, key=match)
            if not match(t):
                continue
            near = set(terms(docs[t]))
            src = None
        extra = sorted(near - q, key=lambda w: (-weights.get(w, 0), w))[:6]
        result[side] = (t, q, set(extra), src)
    return result


def candidates(scope, arm, side, seed, bank, weights, before, cut):
    anchor, q, extra, src = seed
    augmented = arm == "event"
    best = {}
    for win in bank.values():
        if win.turn in before or not win.src["day"]:
            continue
        shared = win.desc & q
        local = (win.desc & extra) if augmented else set()
        same = bool(augmented and src and src["day"] == win.src["day"])
        donor = bool(same and not src["year"] and eligible(src, win.src, cut))
        if not shared and len(local) < 2:
            continue
        if len(local | shared) < 2 and not (same or (len(q) == 1 and shared)):
            continue
        score = sum(weights.get(w, 0) for w in sorted(shared)) + 0.8 * sum(
            weights.get(w, 0) for w in sorted(local)
        )
        full = win.src["year"] > 0
        rank = (donor, same and full, score + int(full), -win.turn, -win.uid)
        if win.turn not in best or rank > best[win.turn][0]:
            best[win.turn] = (
                rank,
                {
                    "scope": scope,
                    "seed": anchor,
                    "side": "ab".index(side),
                    "uid": win.turn,
                    "shared": len(shared | local),
                },
            )
    return [v for _, v in sorted(best.values(), key=lambda p: p[0], reverse=True)]


def pack(scope, before, protected, sizes, ranked):
    """Retain whole passages. Never remove an accepted lead to insert another."""
    budget = sum(sizes[t] for t in before)
    locked = sorted(protected)
    remaining = list(before)
    leads = []
    inserted = []
    for i in range(max(map(len, ranked), default=0)):
        for side, rows in enumerate(ranked):
            if i >= len(rows) or sum(x["side"] == side for x in leads) >= 2:
                continue
            x = rows[i]
            t = x["uid"]
            if t in inserted or t in before:
                continue
            trial = remaining.copy()
            for drop in [None, *reversed(remaining)]:
                if drop in protected:
                    continue
                if drop is not None:
                    trial.remove(drop)
                if (
                    len(trial) + len(inserted) + 1 <= len(before)
                    and sum(sizes[k] for k in trial + inserted + [t]) <= budget
                ):
                    remaining = trial
                    inserted.append(t)
                    leads.append(x)
                    break
    after = remaining + inserted
    p = {
        "scope": scope,
        "before": before,
        "locked": locked,
        "after": after,
        "sizes": [sizes[t] for t in after],
        "budget": budget,
        "leads": leads,
    }
    assert safe(p)
    return p


def trace(name, arm, p, docs):
    new = {r["uid"] for r in p["leads"]}
    by_side = [sum(r["side"] == i for r in p["leads"]) for i in range(2)]
    return {
        "name": name,
        "arm": arm,
        "budget": p["budget"],
        "chars": sum(p["sizes"]),
        "count": len(p["after"]),
        "in": len(new),
        "out": len(set(p["before"]) - set(p["after"])),
        "left": by_side[0],
        "right": by_side[1],
        "turns": " ".join(map(str, p["after"])),
        "context": digest([docs[t] for t in p["after"]]),
    }
