"""Read-only adapter for known source roles, unbound event candidates and authored controls."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from contract import decide
from deliver import deliver
from dialogue_pack import chats
from examples import NOTES
from inventory import addresses
from measure import save
from reports import table


def claim(
    scope,
    key,
    document,
    address,
    quote,
    subject,
    predicate,
    value,
    recorded,
    since=None,
    until=None,
    mode="possible",
    replaces="",
):
    return {
        "scope": scope,
        "id": key,
        "document": document,
        "address": address,
        "quote": quote,
        "subject": subject,
        "predicate": predicate,
        "object": value,
        "recorded": recorded,
        "since": since,
        "until": until,
        "mode": mode,
        "replaces": replaces,
    }


def request(row, known, at, rule="one", complete=None, target=None):
    return {
        "scope": row["scope"],
        "subject": row["subject"],
        "predicate": row["predicate"],
        "known": known,
        "at": at,
        "rule": rule,
        "complete": complete,
        "target": target,
    }


def read(rows, req):
    if any(x["recorded"] is None for x in rows):
        raise ValueError("snapshot needs a recorded coordinate")
    return deliver(decide(rows, **req), "answer", rows)


def role(scope, document, address, quote, value, tick):
    # This predicate covers the entry at its receipt tick only. It has no
    # event-time semantics, even when the quote itself contains a date.
    return claim(
        scope,
        "role/" + address,
        document,
        address,
        quote,
        address,
        "source_role",
        value,
        tick,
        tick,
        tick + 1,
        "assert",
    )


def metadata(counts, scope, document, key, text, value, tick):
    item = role(scope, document, key, text, value, tick)
    result = read([item], request(item, tick, tick, complete=True))
    assert result["evidence"] == [item] and result["evidence"][0] is not item
    if text and value:
        assert result["basis"] == [item["id"]] and result["values"] == [value]
    else:
        assert result["status"] == "unknown"
    counts["metadata"].update(
        requests=1,
        raw=1,
        answered=int(result["status"] == "supported"),
        unknown=int(result["status"] == "unknown"),
    )
    return item


def project(s, out):
    totals = defaultdict(Counter)
    native = s / "evidence-stop-v1/native"
    for scope, ts, _ in chats(s, False):
        _, docs = addresses(ts)
        reports = json.loads((native / "input" / (scope + ".json")).read_text())[
            "reports"
        ]
        for j, (k, t) in enumerate(docs.items(), 1):
            assert int(k[1:]) == j
            metadata(totals, scope, scope, k, t["content"], t["role"], j)
        slots = defaultdict(list)
        for rec in reports:
            k = rec["id"]
            assert rec["text"] == docs[k]["content"]
            for i, f in enumerate(rec["fields"] or []):
                # A phrase is a local candidate slot, never a bound world entity.
                item = claim(
                    scope,
                    f"field/{k}/{i}",
                    scope,
                    k,
                    rec["text"],
                    "",
                    f["key"],
                    f["value"],
                    int(k[1:]),
                )
                slots[f["key"]].append(item)
        for rows in slots.values():
            result = read(rows, request(rows[0], len(docs), None, complete=False))
            assert result["status"] == "unknown" and len(result["evidence"]) == len(
                rows
            )
            totals["unbound_fields"].update(
                requests=1,
                raw=len(rows),
                answered=0,
                unknown=1,
                multiple_values=int(len({r["object"] for r in rows}) > 1),
            )
        # Check one two-hop report sequence from each native NEXT history.
        a, b, c = reports[:3]
        tick = int(c["id"][1:])
        rows = [
            claim(
                scope,
                "next/" + v["id"],
                scope,
                v["id"],
                v["text"],
                u["id"],
                "reported_before",
                v["id"],
                int(v["id"][1:]),
                tick,
                tick + 1,
                "assert",
            )
            for u, v in [(a, b), (b, c)]
        ]
        # A closed prefix of three reports, as of its third receipt only.
        query = request(rows[0], tick, tick, "strict_order", True, c["id"])
        assert not any(
            x["subject"] == query["subject"] and x["object"] == query["target"]
            for x in rows
        )
        verdict = read(rows, query)
        assert verdict["status"] == "supported" and set(verdict["basis"]) == {
            r["id"] for r in rows
        }
        partial = read(rows[:1], dict(query, complete=False))
        assert partial["status"] == "unknown" and not partial["values"]
        totals["receipt_prefix"].update(
            requests=1, raw=0, answered=1, unknown=0, partial_withheld=1
        )
    raw = table(NOTES / "reports.csv")
    stats = defaultdict(Counter)
    for k, r in raw.items():
        metadata(
            stats, "fiction", "fiction", k, r["text"], r["source"], int(r["received"])
        )
    for row in json.loads((native / "control/fiction/partition.json").read_text()):
        src = row["source"]
        for state in ("conditional", "open", "no_clock"):
            for i, pair in enumerate(row[state]):
                k = pair[0]
                # The candidate names two report addresses. Neither subject
                # identity nor direction of occurrence is certified.
                items = [
                    claim(
                        "fiction",
                        f"{src}/{state}/{i}/{x}",
                        "fiction",
                        x,
                        raw[x]["text"],
                        src,
                        "candidate_order",
                        k,
                        int(raw[x]["received"]),
                    )
                    for x in (src, k)
                ]
                at = max(r["recorded"] for r in items)
                if row["stage"] == "arrival":
                    assert at <= int(raw[src]["received"])
                result = read(items, request(items[0], at, None, "many", False))
                assert result["status"] == "unknown" and len(result["evidence"]) == 2
                stats[row["stage"] + "_" + state].update(
                    requests=1, raw=2, answered=0, unknown=1
                )
    keys = (
        "requests",
        "raw",
        "answered",
        "unknown",
        "multiple_values",
        "partial_withheld",
    )
    save(
        out / "projection.csv",
        [
            dict(corpus=n, kind=k, **{f: v[f] for f in keys})
            for n, counts in [("beam", totals), ("fiction", stats)]
            for k, v in counts.items()
        ],
    )


if __name__ == "__main__":
    project(*map(Path, sys.argv[1:]))
