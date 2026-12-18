"""Exposed diagnostic for explicitly scaled self-reports. Never enters the reader."""

import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from clauses import csv_rows
from fields_ingest import STAMP, calendar_fields
from history_records import UNSAFE, choose
from independent_gate import day
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from resolve_audit import labels

NUMBER = r"\d+(?:\.\d+)?"
SCALE = re.compile(rf"(?<![\w./+-])({NUMBER})(%|/({NUMBER}))(?![\w/%]|\.\d)")
VERB = re.compile(
    r"\b(I|We) (rated|assessed|scored|ranked|evaluated|measured|recorded) (my|our) ([a-z]+(?:[- ][a-z]+){0,5}?) (?:at |as |to )?$",
    re.IGNORECASE,
)
RISK = re.compile(
    r"\b(?:about|perhaps|approximately|almost|planned|not|roughly|between|around|later|prior|previous|expected)\b|[?\"“”]",
    re.IGNORECASE,
)


def parse_rating(scope, text):
    hits = list(SCALE.finditer(text))
    if len(hits) != 1 or UNSAFE.search(text) or RISK.search(text):
        return None
    a = hits[0]
    v = VERB.search(text[: a.start()])
    if not v or (v[1].lower(), v[3].lower()) not in (("i", "my"), ("we", "our")):
        return None
    if v.start() and not text[: v.start()].strip().lower().startswith("on "):
        return None
    stamps = list(STAMP.finditer(text))
    if len(stamps) != 1:
        return None
    c = calendar_fields(text)
    if not c["day"] or c["relation"] != "on":
        return None
    if stamps[0].start() > a.end() and not re.fullmatch(
        r"(?:\s+in (?:my|our|the) [a-z -]+)?\s+on\s+",
        text[a.end() : stamps[0].start()],
        re.IGNORECASE,
    ):
        return None
    if stamps[0].end() <= v.start() and text[stamps[0].end() : v.start()].strip(" ,"):
        return None
    den = Decimal(a[3] or "100")
    if not den or Decimal(a[1]) > den:
        return None
    key = {
        "scope": scope,
        "actor": v[1].lower(),
        "action": v[2].lower(),
        "owner": v[3].lower(),
        "subject": v[4].lower(),
    }
    return key, day(c), a[0], a[2]


def run(f, store, base, notes):
    data = defaultdict(list)
    for inv in csv_rows(store / "inventory.csv"):
        scope = inv["scope"]
        path = f / "inputs" / (scope + ".json")
        src = store / "store" / path.name
        assert sha(path) == inv["input_sha"] and sha(src) == inv["store_sha"]
        raw = dict(load(path))
        for x in load(src):
            if not x["day"]:
                continue
            text = raw[x["turn"]][x["lo"] : x["hi"]]
            rating = parse_rating(scope, text)
            if rating:
                key, d, val, unit = rating
                row = {
                    "key": key,
                    "day": d,
                    "id": digest([scope, x["turn"], x["lo"], x["hi"], text]),
                    "head": {"tick": x["turn"], "value": val},
                }
                data[scope].append((row, unit))
    trials = []
    records = []
    for scope, items in data.items():
        rows = [x for x, _ in items]
        tick = max(r["head"]["tick"] for r in rows) + 1
        for x, unit in items:
            old = x["head"]["value"]
            q = {
                "key": x["key"],
                "tick": tick,
                "day": x["day"],
                "old": old,
                "fresh": ("0" if Decimal(old[: -len(unit)]) else "0.1") + unit,
            }
            r = {
                "scope": scope,
                "turn": x["head"]["tick"],
                "key": x["id"],
                "full": int(bool(x["day"])),
                "style": "percent" if unit == "%" else "fraction",
            }
            for mode in ("target", "wrong_scale", "stale"):
                check = q.copy()
                candidates = rows
                if mode == "wrong_scale":
                    check["old"] = old[: -len(unit)] + ("/10" if unit == "/5" else "/5")
                if mode == "stale":
                    check["tick"] += 1
                    candidates = [
                        v
                        if v != x or not r["target"]
                        else v | {"head": {"tick": tick, "value": q["fresh"]}}
                        for v in rows
                    ]
                hit = choose(check, candidates)
                trials.append(({"request": check, "records": candidates}, hit))
                assert hit in (None, x["id"]) and (mode == "target" or hit is None)
                r[mode] = int(hit is not None)
            records.append(r)
    if trials:
        assert proof("HistoryGate", [t for t, _ in trials]) == [a for _, a in trials]
    cited = defaultdict(set)
    for n, _, _, g in labels(base):
        if g:
            cited[n.rsplit("-", 1)[0]].update(g[0] | g[1])
    for r in records:
        r["cited"] = int(r["turn"] in cited[r["scope"]])
    if records:
        save(notes / "ratings.csv", records)
    print(
        "ratings",
        len(records),
        Counter(r["style"] for r in records),
        {k: sum(r[k] for r in records) for k in ("full", "target", "cited")},
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
