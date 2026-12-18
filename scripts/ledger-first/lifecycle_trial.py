"""Replay fixed answer packets. An appointment and a completed event are distinct."""

import re
import sys
from collections import Counter
from pathlib import Path

from axes_trial import excerpt
from clauses import LIMIT, csv_rows
from compound_schedule import lookup
from endpoint_refs import fragments
from lifecycle import APPT, Calendar, check, reading
from measure import save, sha
from reader import digest, load
from resolve_audit import labels


def appointments(events, arm, text):
    for e in events:
        if e["kind"] != "book" or e["actor"] != "i":
            continue
        match = APPT.search(e["subject"])
        if not match:
            continue
        trace = [v for v in events if v["state"] and v["state"]["uid"] == e["id"]]
        if arm == "first":
            trace = trace[:1]
        s = trace[-1]["state"]
        if not s["slot"] or any(
            v["source"] not in excerpt(text, v["turn"]) for v in trace
        ):
            continue
        yield {
            "kind": match[0],
            "key": e["id"],
            "turn": e["turn"],
            "phrase": e["source"],
            "evidence": e["source"],
            "slot": s["slot"],
            "occurred": False,
        }


def readings(annotations, ref, ranks, text, selected, arm):
    stats = Counter()
    for a in annotations:
        who = a[arm]
        if not who or a["actors"][arm] != who:
            continue
        stats["prior"] += int(str(a["turn"]) == selected)
        if a["turn"] not in ranks or a["raw"] not in excerpt(text, a["turn"]):
            continue
        stats["visible"] += 1
        if not a["people"] and not any(
            x == who
            and re.search(
                r"\b" + re.escape(who) + r"\b", excerpt(text, t), re.IGNORECASE
            )
            for t, x in a["previous"]
        ):
            continue
        stats["grounded"] += 1
        stats["named"] += int(
            bool(re.search(r"\b" + re.escape(who) + r"\b", ref, re.IGNORECASE))
        )
    return {arm + "_" + k: stats[k] for k in ("prior", "visible", "grounded", "named")}


def search(prev, lab, notes):
    frozen = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-independent/hashes.csv")
    }
    index = {}
    for r in csv_rows(notes / "inventory.csv"):
        path = lab / "store" / (r["scope"] + ".json")
        assert sha(path) == r["sha"]
        index[r["scope"]] = load(path)
    assert len(index) == 100
    for p in ("ranks.json", "split/packets.json"):
        assert sha(prev / p) == frozen[p]
    ranks = load(prev / "ranks.json")
    packets = load(prev / "split/packets.json")
    rows = []
    for r in csv_rows(lab / "base/choices.csv"):
        if r["arm"] != "replace":
            continue
        name = r["name"]
        data = index[name.rsplit("-", 1)[0]]
        packet = packets[name]
        text = packet["evidence"]
        assert digest(text) == r["packet"] and len(text) <= LIMIT
        refs = fragments(packet["question"])
        for j, k in enumerate("ab"):
            row = {
                "name": name,
                "side": k,
                "parsed": int(bool(refs)),
                "prior": r["turn_" + k],
                "packet": r["packet"],
            }
            ranked = ranks[name + k.upper()]["rrf"] if refs else []
            assert len(ranked) <= 24
            for arm in ("nearest", "candidate"):
                row.update(
                    readings(
                        data["annotations"],
                        refs[j] if refs else "",
                        ranked,
                        text,
                        r["turn_" + k],
                        arm,
                    )
                )
            for arm in ("first", "history"):
                items = list(appointments(data["events"], arm, text))
                match = (
                    lookup(refs[j], ranked, text, items) if refs and not r[k] else None
                )
                row[arm] = match["turn"] if match else ""
                row[arm + "_key"] = match["key"] if match else ""
            rows.append(row)
    assert len(rows) == 400
    save(lab / "endpoint.csv", rows)


def grade(b, lab, notes):
    scores = lab / "base/notes/temporal-compounds/credit.csv"
    assert sha(scores) == sha(notes.parent / "temporal-compounds/revised/credit.csv")
    gold = {name: g for name, _, _, g in labels(b)}
    base = {r["name"]: r for r in csv_rows(scores) if r["arm"] == "replace"}
    assert len(base) == 200
    rows = csv_rows(lab / "endpoint.csv")
    for r in rows:
        g = gold[r["name"]]
        assert r["packet"] == base[r["name"]]["packet"]
        for arm in ("first", "history"):
            r[arm + "_hit"] = (
                int(bool(r[arm]) and int(r[arm]) in g["ab".index(r["side"])])
                if g
                else ""
            )
            if r[arm]:
                assert not int(base[r["name"]]["direct"])
    print(
        "diagnostic",
        {
            k: sum(int(r[k] or 0) for r in rows)
            for k in rows[0]
            if k.startswith(("nearest_", "candidate_"))
        },
    )
    for r in rows:
        if r["history"] or r["first"]:
            print(
                "schedule",
                r["name"],
                r["side"],
                r["first"],
                r["history"],
                r["history_hit"],
            )
    reduced = [
        {k: v for k, v in r.items() if k != "packet"}
        for r in rows
        if any(r[k] for k in ("first", "history", "prior"))
        or any(int(r[k]) for k in ("nearest_visible", "candidate_visible"))
    ]
    save(notes / "selected.csv", reduced)
    summary = []
    for arm in ("replace", "first", "history"):
        extra = sum(bool(r.get(arm)) for r in rows)
        hits = sum(int(r.get(arm + "_hit") or 0) for r in rows)
        summary.append(
            {
                "arm": arm,
                "n": len(base),
                "parsed": sum(int(r["parsed"]) for r in base.values()),
                "completed_endpoints": sum(bool(r["prior"]) for r in rows),
                "scheduled": extra,
                "scorable": sum(bool(gold[x]) for x in base),
                "source_hits": hits
                + sum(int(r["source_hits"] or 0) for r in base.values()),
                **{
                    k: sum(float(r[k]) for r in base.values())
                    for k in (
                        "direct",
                        "original",
                        "corrected",
                        "original_pair",
                        "corrected_pair",
                    )
                },
            }
        )
    save(notes / "scores.csv", summary)
    print(summary[-1])
    save(
        notes / "checksums.csv",
        [
            {"path": str(p.relative_to(lab)), "sha256": sha(p)}
            for p in (lab / "endpoint.csv", scores, lab / "base/choices.csv")
        ],
    )


def transfer(lab, notes):
    rows = []
    tests = []
    for inv in csv_rows(notes / "inventory.csv"):
        for e in load(lab / "store" / (inv["scope"] + ".json"))["events"]:
            if e["kind"] != "book" or e["actor"] != "i":
                continue
            subj = e["subject"]
            for outcome in ("cancel", "occur"):
                c = Calendar(e["scope"])
                texts = [
                    f"On April 1, 2032, I booked my {subj} for April 10, 2032.",
                    f"On April 3, 2032, I moved my {subj} from April 10, 2032 to April 12, 2032.",
                    f"I cancelled my {subj} for April 10, 2032.",
                    f"I cancelled my {subj} for April 12, 2032."
                    if outcome == "cancel"
                    else f"I attended my {subj} on April 13, 2032.",
                ]
                for t, text in enumerate(texts, 1):
                    c.add(t, text)
                tests.extend(c.tests)
                uid = c.events[0]["id"] if c.events else ""
                a, m, s, z = [reading(c.events, uid, t) or {} for t in range(1, 5)]
                rows.append(
                    {
                        "id": e["id"],
                        "ending": outcome,
                        "book": int(a.get("slot") == "2032-04-10"),
                        "move": int(m.get("slot") == "2032-04-12"),
                        "stale": int(
                            bool(s)
                            and s == m
                            and len(c.events) == 4
                            and c.events[2]["state"] is None
                        ),
                        "end": int(
                            bool(z)
                            and (
                                z["cancelled"] and not z["slot"] and not z["actual"]
                                if outcome == "cancel"
                                else z["actual"] == "2032-04-13"
                                and z["slot"] == "2032-04-12"
                                and not z["cancelled"]
                            )
                        ),
                    }
                )
    check(tests, [], [])
    print(
        "planted",
        len(rows),
        len(tests),
        Counter(k for r in rows for k, v in r.items() if v == 0),
    )
    save(notes / "transfer.csv", rows)


if __name__ == "__main__":
    {"search": search, "grade": grade, "transfer": transfer}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
