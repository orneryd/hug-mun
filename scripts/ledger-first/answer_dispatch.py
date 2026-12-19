"""Report-local compatibility. Uncertain tags can retrieve, but cannot rule tracks out."""

import re

from agreement_routes import possible, shortest
from answer_gate import verify
from clauses import csv_rows
from group_dispatch import TOKENS, reading
from group_words import locate
from measure import save
from specialist_extract import fictional


def positions(text, pattern):
    size = len(pattern)
    none = "?" * size
    if re.search(
        r"\b(?:unsure|glare|maybe|uncertain|possibly|like|unclear|might|not sure|perhaps)\b",
        text,
        re.IGNORECASE,
    ):
        return none
    marks = [set() for _ in pattern]
    for rx, right in [
        (
            r"(?i:\b(?:start(?:s|ed|ing)?(?: with)?|beginning|first (?:two|three|four)(?: characters)?)\s+)([A-Z0-9]+)\b",
            False,
        ),
        (r"\b([A-Z0-9]+)(?i: at the (?:start|beginning)\b)", False),
        (r"(?i:\b(?:ends? in|last two)\s+)([A-Z0-9]+)\b", True),
        (r"(?i:\b(?:read|plate|tag)\s+)([A-Z0-9]{" + str(size) + r"})\b", False),
    ]:
        for token in re.findall(rx, text):
            if len(token) <= size:
                start = size - len(token) if right else 0
                for i, w in enumerate(token, start):
                    marks[i].add(w)
    for j, word in enumerate(("first", "second", "third", "fourth", "last")):
        index = size - 1 if word == "last" else j
        if index < size:
            marks[index].update(
                re.findall(
                    r"(?i:\b" + word + r" (?:symbol|character) )([A-Z0-9])\b", text
                )
            )
    return "".join(
        w if opts == {w} else "?" for w, opts in zip(pattern, marks, strict=True)
    )


def place(text, places):
    seen = set()
    for m in re.finditer(
        r"\b(?:"
        + "|".join(map(re.escape, sorted(places, key=len, reverse=True)))
        + r")\b",
        text,
    ):
        if not re.search(
            r"\b(?:toward[s]?|to|from)\s+$", text[: m.start()], re.IGNORECASE
        ):
            seen.add(places[m[0]])
    return next(iter(seen)) if len(seen) == 1 else ""


def run(gn, base, out, *, inspect=None):
    reports, spec = fictional(gn)
    root = base / "police/full/output"
    old = {x["id"]: x for x in csv_rows(root / "checked-timeline.csv")}
    times = {x["id"]: x for x in csv_rows(root / "clock.csv")}
    blocked = {
        x["report"]
        for x in csv_rows(base / "output/citations.csv")
        if x["mode"] == "full" and x["retained"] == "0"
    }
    anchors = spec["anchors"]
    dist = shortest(spec["minimum_minutes_undirected"])
    final = max([x[-1] for x in anchors] + [int(r["received"]) for r in reports])
    ids = {x: i for i, x in enumerate(sorted({a[0] for a in anchors}), 1)}
    trials = []
    output = []
    for i, r in enumerate(reports, 1):
        s = r["id"]
        obs = old[s]
        x = times[s]
        text = r["text"]
        tokens = TOKENS.findall(text)
        t = locate(tokens, range(1, len(tokens) + 1), x["cue"])
        receipt = int(r["received"])
        minute = int(obs["minute"])
        valid = (
            x["reported_receipt"] == r["received"] == obs["received"]
            and 0 <= minute <= receipt
            and reading(tokens, t, receipt) == minute
            and place(text, spec["places"]) == obs["place"]
            and bool(obs["place"])
        )
        if inspect is None:
            tag = positions(text, obs["pattern"])
        else:
            tag, usable = inspect(r, obs, x)
            valid = valid and usable
        source = (
            "unresolved"
            if s in blocked
            else "relay"
            if obs["origin"] != s
            else "self_claim"
        )
        for arm, cut in [("arrival", receipt), ("final", final)]:
            options = (
                possible(obs | {"pattern": tag}, anchors, dist, cut, True)
                if valid
                else None
            )
            pool = options or []
            lead = ids.get(obs[arm], 0)
            facts = [
                {
                    "id": idx,
                    "scope": i,
                    "role": 8,
                    "value": 0,
                    "grounded": valid,
                    "checked": v in pool,
                    "matched": True,
                }
                for v, idx in ids.items()
            ]
            q = {"scope": i, "role": 8, "lead": lead, "facts": facts}
            trials.append({"left": q, "right": q | {"lead": 0}})
            reason = (
                "unknown"
                if options is None
                else "conflict"
                if not pool
                else "ambiguous"
                if len(pool) > 1
                else "mismatch"
                if ids[pool[0]] != lead
                else "accepted"
            )
            output.append(
                {
                    "report": s,
                    "origin": source,
                    "arm": arm,
                    "reported": obs["pattern"],
                    "checked": tag,
                    "lead": obs[arm],
                    "feasible": " ".join(pool),
                    "reason": reason,
                }
            )
    reverse = {idx: v for v, idx in ids.items()}
    for row, (k, right, days) in zip(output, verify(trials), strict=True):
        assert not right and not days and bool(k) == (row["reason"] == "accepted")
        row["answer"] = reverse.get(k, "")
        row["attributed"] = row["answer"] if row["origin"] == "self_claim" else ""
    save(out / "routes.csv", output)
