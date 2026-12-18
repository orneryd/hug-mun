"""Construct question-blind action records and a dated retrieval projection."""

import sys
from collections import Counter
from pathlib import Path

from assertion_ledger import independent
from assertion_trial import serialize
from clauses import csv_rows
from compound_actions import JOIN, PRONOUN, check, parse_parts, resolve
from fields_ingest import STAMP, calendar_fields, parse, stem
from independent_gate import features, keys
from joint_refs import QUESTION
from leads_luna import write
from measure import save, sha
from provenance_ingest import contexts
from reader import digest, load


def project(scope, turn, text, event, start, stop):
    """Only a locally dated single actor can be a new endpoint."""
    who = event["actor"]
    if len(who["names"]) != 1 or who["names"][0] in PRONOUN:
        return None
    lo, hi = event["begin"], event["hi"]
    quote = text[lo:hi]
    cal = calendar_fields(quote)
    if cal["relation"] != "on" or not cal["day"] or not independent(quote):
        return None
    subject = text[who["lo"] : who["hi"]]
    pred = text[event["lo"] : hi]
    args = parse(subject + " " + pred)
    if not args["safe"] or args["action"] != stem(event["verb"]):
        return None
    key = digest([scope, turn, lo, hi, quote])
    sources = [(key, quote)]
    if event["inherited"]:
        # Require the whole sentence to verify who acted, including intervening clauses.
        sources.append((event["source"], text[start:stop]))
    return (
        args
        | cal
        | {
            "scope": scope,
            "turn": turn,
            "lo": lo,
            "hi": hi,
            "key": key,
            "actor": who["names"][0],
            "method": "direct",
            "planned": False,
            "occurred": True,
            "root": key,
            "pos": event["day"],
            "ordinal": event["day"],
            "quote": quote,
            "keys": keys(quote),
            "terms": features(subject + " " + pred),
            "sources": sources,
            "inherited": event["inherited"],
        }
    )


def build(scope, raw):
    tally = Counter()
    candidates = []
    ledger = []
    tests = []
    for t, text in sorted(raw.items()):
        if not JOIN.search(text):
            continue
        for start, stop, body in contexts(text):
            if not JOIN.search(body):
                continue
            tally["cued"] += 1
            start = text.index(body, start, stop)
            # Keep a declarative lead separate from a trailing request for advice.
            followup = QUESTION.search(body) if body.endswith("?") else None
            stop = start + (followup.start() if followup else len(body))
            parts = parse_parts(scope, t, text, start, stop)
            if len(parts) < 2:
                continue
            tally["parsed"] += 1
            events, links, cases = resolve(parts, True)
            tests.extend(cases)
            _, _, baseline = resolve(parts, False)
            tests.extend(baseline)
            dates = []
            for part in parts[1:]:
                item = part["item"]
                pred = part["begin"]
                chunk = text[pred : item["hi"]]
                cal = calendar_fields(chunk)
                if cal["day"] and cal["relation"] == "on":
                    match = STAMP.search(chunk)
                    dates.append(
                        {
                            "split": pred,
                            "date": pred + match.start(),
                            "day": cal["day"],
                            "month": cal["month"],
                            "year": cal["year"],
                            "action": item["verb"],
                            "allowed": item["allowed"],
                        }
                    )
            ledger.append(
                {
                    "turn": t,
                    "lo": start,
                    "hi": stop,
                    "events": events,
                    "links": links,
                    "dates": dates,
                }
            )
            tally["links"] += len(links)
            tally["pairs"] += len(events) > 1
            for x in events:
                actor = x["actor"]
                assert text[x["lo"] : x["lo"] + len(x["verb"])] == x["verb"]
                assert text[actor["lo"] : actor["hi"]].lower().replace(
                    " and ", "+"
                ).replace(" ", "_") == "+".join(actor["names"])
                tally["actions"] += 1
                tally["inherited"] += x["inherited"]
                tally["group"] += len(actor["names"]) > 1
                tally["unresolved"] += bool(set(actor["names"]) & PRONOUN)
                v = project(scope, t, text, x, start, stop)
                if v:
                    candidates.append(serialize(v))
                    tally["dated"] += 1
                    tally["full"] += bool(v["ordinal"])
                    tally["implicit"] += x["inherited"]
    return tally, ledger, candidates, tests


def run(f, prior, lab, notes):
    hashes = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-assertions/hashes.csv")
    }
    assert sha(prior / "inventory.csv") == hashes["inventory.csv"]
    folder = lab / "actions"
    folder.mkdir(exist_ok=True)
    totals = Counter()
    rows = []
    tests = []
    fields = [
        "cued",
        "parsed",
        "pairs",
        "actions",
        "inherited",
        "group",
        "unresolved",
        "links",
        "dated",
        "full",
        "implicit",
    ]
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        src = f / "inputs" / (scope + ".json")
        assert sha(src) == inv["input"]
        tally, ledger, projections, batch = build(scope, dict(load(src)))
        tests.extend(batch)
        totals.update(tally)
        path = folder / src.name
        write(path, {"ledger": ledger, "candidates": projections})
        rows.append({"scope": scope, **{k: tally[k] for k in fields}, "sha": sha(path)})
    assert len(rows) == 100
    print(totals, len(tests), flush=True)
    check(tests)
    save(notes / "inventory.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
