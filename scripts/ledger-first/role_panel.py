"""Render identical candidate pools with raw or independently checked date relations."""

import sys
from collections import defaultdict
from pathlib import Path

from attach_infer import WORD
from clauses import csv_rows
from field_retain import mentions
from hint_luna import infer
from hint_panel import prepare_records, read_codes
from leads_luna import identity
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from role_epochs import distinct_roles, materialize
from role_extract import KINDS, entries, task
from role_rules import CLASS, decode, project


def target_index(text, start):
    """One-based absolute word number, collapsing every date to one token."""
    total = 0
    last = 0
    for a, b, *_ in mentions(text):
        total += len(WORD.findall(text[last:a])) + 1
        if a == start:
            return total
        last = b
    raise ValueError("missing date")


def ground(f, prior, part, pn, an, n, hints, lab, readings=None):
    out = lab / "output"
    for r in csv_rows(n.parent / "temporal-hints" / "manifest.csv"):
        assert sha(hints / r["file"]) == r["sha256"]
    records = load(hints / "records.json")
    bykey = {(r["scope"], r["turn"], r["start"]): r for r in records}
    codes = read_codes(lab / "fields.csv") if readings is None else None
    seen = set()
    checked = []
    prepared = []
    summary = []
    examples = []
    cases = []
    spot = {x["key"]: x for x in csv_rows(an / "spot-key.csv")}
    used = set()
    for i, (scope, t, stamp, words, text, expected) in enumerate(
        entries(f, prior, part, pn, an, n), 1
    ):
        req = task(words)
        h = identity(req)
        seen.add(h)
        start, _end, m, day, y = stamp
        rec = bykey.get((scope, t, start))
        proposals = (
            project(words, decode(req, codes[h])) if readings is None else readings[i]
        )
        mid = words.index("TARGET")
        base = target_index(text, start) - (mid + 1)
        if rec:
            assert rec["window"] == " ".join(words[max(mid - 14, 0) : mid + 15])
            used.add(rec["uid"])
            rec.update(
                actor="",
                kind="",
                action="",
                attached="",
                prior=" / ".join(
                    dict.fromkeys(x["raw"] for x in proposals if x["raw"])
                ),
            )
        origin = rec["uid"] if rec else 1000000 + i
        key = digest([scope, t, start])
        for x in proposals:
            s = x["source"]
            k = x["accepted"]
            checked.append(x)
            if s["status"]:
                summary.append(
                    {
                        "key": key,
                        "slot": x["slot"],
                        "set": scope if expected else "beam",
                        "indexed": int(bool(rec)),
                        "role": KINDS[s["status"]],
                        **x["facts"],
                        "accepted": k,
                    }
                )
            if expected:
                examples.append(
                    {
                        "set": scope,
                        "case": t + 1,
                        "offset": start,
                        "slot": x["slot"],
                        "event_token": s["event"] + base if s["event"] else 0,
                        "raw": x["raw"],
                        "guarded": x["validated"],
                    }
                )
            if not k or (not rec and not expected):
                continue
            event = digest([scope, t, base + s["event"]])
            prepared.append(
                {
                    "event": event,
                    "role": k,
                    "origin": origin,
                    "day": f"{y:04}-{m:02}-{day:02}" if y else f"--{m:02}-{day:02}",
                    "since": t + 1,
                    "cue": base + s["cue"],
                    "action": base + s["action"],
                    "link": base + s["link"] if s["link"] else 0,
                    "slot": x["slot"],
                    "hint": x["validated"],
                }
            )
        if expected or key in spot:
            want = expected.split("|")[0] if expected else spot[key]["status"]
            item = {
                "set": scope if expected else "spot",
                "case": t + 1 if expected else key,
                "offset": start,
                "want": want,
            }
            for arm in ("raw", "guarded"):

                def status(x, arm=arm):
                    return x["accepted"] if arm == "guarded" else x["source"]["status"]

                roles = {CLASS[status(x)] for x in proposals if status(x)}
                item[arm] = "".join(sorted(roles)) or "U"
                item[arm + "_false"] = int(
                    "O" not in want
                    and any(
                        CLASS[status(x)] == "O" and x["source"]["action"]
                        for x in proposals
                    )
                )
                item[arm + "_action"] = (
                    ""
                    if expected
                    else int(
                        any(
                            status(x)
                            and str(x["source"]["action"])
                            in spot[key]["actions"].split()
                            for x in proposals
                        )
                    )
                )
            cases.append(item)
    assert len(used) == len(records) == len(bykey)
    if readings is None:
        assert seen == set(codes)
    else:
        assert len(readings) == i
    assert sum(r["set"] == "spot" for r in cases) == len(spot) == 20
    assert proof("TimeRole", [x["facts"] for x in checked]) == [
        x["accepted"] for x in checked
    ]
    unique = distinct_roles(prepared)
    result = materialize(lab, unique)
    grouped = defaultdict(list)
    tracks = defaultdict(set)
    for anchor, k, origin, day, c, a, l, slot, note in result:
        grouped[origin].append((slot, k, note))
        if origin < 1000000:
            tracks[anchor].add(k)
    for r in records:
        links = sorted(grouped[r["uid"]])
        r["attached"] = " / ".join(x[2] for x in links)
        r["kind"] = CLASS[links[0][1]] if links else "U"
    save(out / "relations.csv", summary)
    save(out / "examples.csv", examples)
    save(out / "evaluation.csv", cases)
    save(
        out / "projection.csv",
        [
            {
                "slots": len(checked),
                "beam_mentions": 2547,
                "indexed": len(records),
                "claims": len(result),
                "collapsed": len(prepared) - len(result),
                "beam_claims": sum(x[2] < 1000000 for x in result),
                "beam_anchors": len(tracks),
                "multiple_roles": sum(len(v) > 1 for v in tracks.values()),
                "completion_and_due": sum({2, 5} <= v for v in tracks.values()),
            }
        ],
    )
    return records


def run(mode, f, prior, part, pn, an, n, hints, att, prev, lab):
    records = ground(f, prior, part, pn, an, n, hints, lab)
    jobs = prepare_records(records, part, att, lab, prev, lab / "output")
    old = load(hints / "plans.json")
    plans = load(lab / "plans.json")
    assert len(plans) == len(old) == 200
    for key, item in plans.items():
        assert item["ids"] == old[key]["ids"] and item["plain"] == old[key]["plain"]
    if mode == "live":
        infer(lab, jobs, lab / "picks.csv")
    else:
        assert mode == "replay" and set(jobs) == set(read_codes(lab / "picks.csv"))


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
