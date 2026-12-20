"""Evidence candidates only. Date values and answer references are invisible here."""

import sys
from pathlib import Path

from clauses import csv_rows
from independent_search import terms
from measure import save, sha
from parallel_search import structured
from window_pack import questions
from window_trial import records, role


def strength(words):
    """Closest occurrence of each term, discounted beyond a closer competing date."""
    i = words.index("TARGET")
    others = [j for j, v in enumerate(words) if v == "OTHER"]
    out = {}
    for j, v in enumerate(words):
        if v in ("TARGET", "OTHER"):
            continue
        distance = abs(i - j)
        rival = any(abs(x - j) < distance for x in others)
        value = (0.25 if rival else 1) / (1 + distance / 8)
        for term in terms(v):
            out[term] = max(out.get(term, 0), value)
    return out


def score(q, shared, fields, idf, local):
    return sum(
        idf.get(t, 1) * (0.25 if t in shared else 1) * (fields[t] if local else 1)
        for t in sorted(q & fields.keys())
    )


def diversify(order, ordered, roles, events):
    """Reserve a slot only for a matching role and a different role of the same event key."""
    if len(order) < 2:
        return list(order)
    for anchor in order:
        if not roles[anchor] or not events[anchor]:
            continue
        for other in ordered:
            if roles[other] == -roles[anchor] and events[anchor] == events[other]:
                if other in order:
                    return list(order)
                drop = order[-1] if order[-1] != anchor else order[-2]
                return [j for j in order if j != drop] + [other]
    return list(order)


def select(s, notes, lab):
    asks = {}
    for n, (_, words, x) in questions(s, notes).items():
        asks[n] = [set(terms(structured(words, x, k, True))) for k in "ab"]
    ranks = {(r["name"], r["arm"], r["side"]): r for r in csv_rows(lab / "native.csv")}
    picks = []
    for n, arm, bank, idf, _ in records(s, notes, lab):
        values = {j: strength(w.words) for j, w in bank.items()}
        shared = asks[n][0] & asks[n][1]
        for k, q in zip("ab", asks[n], strict=True):
            r = ranks[n, arm, k]
            order = list(map(int, r["order"].split()))
            wanted = int(r["wanted"])
            roles = {j: role(w, wanted) for j, w in bank.items()}
            events = {j: w.src["event"] for j, w in bank.items()}
            selection = {}
            for local in (False, True):
                key = "local" if local else "flat"
                scores = {j: score(q, shared, v, idf, local) for j, v in values.items()}
                ranked = sorted(bank, key=lambda j: -scores[j])
                within = sorted(order, key=lambda j: -scores[j])
                selection[key] = ranked[0] if ranked and scores[ranked[0]] > 0 else 0
                selection[key + "5"] = within[0] if within else 0
                if local:
                    alt = diversify(order, ranked, roles, events)
                    assert len(alt) == len(set(alt)) == len(order) <= 5
                    selection["reserve"] = max(alt, key=scores.get) if alt else 0
                    selection["changed"] = int(order != alt)
                    selection["mixed"] = int({1, -1} <= {*roles.values()})
            picks.append(dict(name=n, arm=arm, side=k, **selection))
    assert len(picks) == len(ranks) == 2400
    save(lab / "picks.csv", picks)
    files = [
        "windows.csv",
        "inventory.csv",
        "native.csv",
        "motion.csv",
        "picks.csv",
        "controls/distinct.csv",
    ]
    save(lab / "seal.csv", [{"file": f, "sha256": sha(lab / f)} for f in files])


if __name__ == "__main__":
    select(*map(Path, sys.argv[1:]))
