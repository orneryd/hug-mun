"""Five publishable examples. Hand-tagged phrases and small lexical retrieval control."""

import json
import os
import re
import sys
from pathlib import Path

from chunks import packet, tracks, words
from handoff import envelope
from present import response, standalone
from query import query

# Each message supplies its original text, literal verb, actor, object,
# optional value, candidate unit, cues and review neighbors.
CASES = [
    (
        "bike",
        "When did I pick up my bike?",
        [
            (
                "I plan to pick up my bike on Friday.",
                "plan",
                "I",
                "bike",
                "Friday",
                "weekday",
                ["modal_cue"],
                [],
            ),
            ("Did you get a call from the shop?", "", "", "", "", "", [], []),
            (
                "The shop marked the bike ready.",
                "marked",
                "The shop",
                "bike",
                "ready",
                "state",
                [],
                ["u5"],
            ),
            (
                "The mechanic said the bike still needs a chain.",
                "said",
                "The mechanic",
                "bike",
                "needs a chain",
                "state",
                [],
                ["u3"],
            ),
        ],
    ),
    (
        "testing",
        "How long did testing take, and was it finished before the deadline?",
        [
            (
                "I started testing on May 2, 2026.",
                "started",
                "I",
                "testing",
                "May 2, 2026",
                "date",
                [],
                [],
            ),
            (
                "I set a testing deadline of May 12, 2026.",
                "set",
                "I",
                "deadline",
                "May 12, 2026",
                "date",
                ["deadline"],
                [],
            ),
            (
                "I finished testing on May 9, 2026.",
                "finished",
                "I",
                "testing",
                "May 9, 2026",
                "date",
                [],
                [],
            ),
        ],
    ),
    (
        "refund",
        "How much of my $200 trip budget remains after the ticket purchase?",
        [
            (
                "I set the trip budget at $200.",
                "set",
                "I",
                "trip budget",
                "$200",
                "USD",
                [],
                [],
            ),
            (
                "I paid $153 for the trip ticket.",
                "paid",
                "I",
                "trip ticket",
                "$153",
                "USD",
                [],
                ["u5"],
            ),
            (
                "Correction to the trip ticket price. I paid $135, not $153.",
                "paid",
                "I",
                "trip ticket",
                "$135",
                "USD",
                ["correction"],
                ["u3"],
            ),
        ],
    ),
    (
        "visit",
        "What time is my visit on Saturday?",
        [
            (
                "I put the Saturday visit on my calendar for 3 PM.",
                "put",
                "I",
                "visit",
                "3 PM",
                "clock",
                [],
                ["u3"],
            ),
            (
                "My invitation lists the Saturday visit at 4 PM.",
                "lists",
                "My invitation",
                "visit",
                "4 PM",
                "clock",
                [],
                ["u1"],
            ),
        ],
    ),
    (
        "plate",
        "What five characters does report A give for the plate? Use ? for every unknown position and keep reports separate.",
        [
            (
                "Report A lists the plate as Q7???. Only the first two characters were visible.",
                "lists",
                "Report A",
                "plate",
                "Q7???",
                "pattern",
                [],
                [],
            ),
            (
                "Report B lists the plate as ???42. Only the last two characters were visible.",
                "lists",
                "Report B",
                "plate",
                "???42",
                "pattern",
                [],
                [],
            ),
        ],
    ),
]


def span(text, phrase):
    if not phrase:
        return []
    start = text.index(phrase)
    return [start, start + len(phrase)]


def ingest(topic, messages):
    docs = {}
    users = []
    replies = []
    for j, (text, verb, actor, obj, value, unit, flags, review) in enumerate(messages):
        frames = []
        if verb:
            key = f"u{2 * len(users) + 1}"
            users.append(key)
            frames = [
                [
                    0,
                    len(text),
                    *span(text, verb),
                    verb,
                    span(text, actor),
                    span(text, obj),
                    flags,
                ]
            ]
        else:
            key = f"a{2 * len(users)}"
            replies.append([users[-1], key])
        fields = [[*span(text, value), unit]] if value else []
        r = envelope(key, text, frames, [], review)
        r.update(
            speaker="user" if verb else "assistant",
            recorded=f"2026-06-{1 + j:02}T12:00:00Z",
            fields=fields,
        )
        docs[key] = r
    return docs, tracks([{"form": topic, "role": "topic", "ids": users}]), replies


def select(scope, question, docs, streams, replies):
    terms = words(question)
    matches = {k: sorted(terms & words(r["original"])) for k, r in docs.items()}
    anchors = sorted(
        (k for k in matches if k.startswith("u")), key=lambda k: -len(matches[k])
    )[:2]
    selected = anchors + [a for u, a in replies if u in anchors]
    sample = {
        "scope": scope,
        "question": question,
        "event_gap": "unresolved",
        "passages": [packet(docs[k], terms, streams[k]) for k in selected],
        "reply_pairs": [pair for pair in replies if pair[0] in anchors],
    }
    return sample, {"terms": sorted(terms), "overlap": matches, "anchors": anchors}


def replay(root, model, scope, question, lines):
    topic = "trip" if scope == "refund" else scope
    docs, streams, replies = ingest(topic, lines)
    sample, search = select(scope, question, docs, streams, replies)
    preview = response(
        sample, docs.__getitem__, {k: r["fields"] for k, r in docs.items()}
    )
    ids = list(standalone(preview))
    returned = query(root, model, docs, [ids])[0]
    payload = response(
        sample, returned.__getitem__, {k: r["fields"] for k, r in returned.items()}
    )
    assert payload == preview and len(standalone(payload)) == len(docs)
    statement = re.search(
        r"const packetQuery = `([^`]+)`",
        Path(__file__).with_name("query.go.txt").read_text(),
    )[1]
    return {
        "id": scope,
        "messages": docs,
        "search": search,
        "sample": sample,
        "query": {
            "statement": statement,
            "parameters": {"key": "page-0"},
            "includes": ids,
        },
        "reports": returned,
        "payload": payload,
    }


def run(root, model, output):
    examples = [replay(root, model, *case) for case in CASES]
    output.mkdir(exist_ok=True)
    if os.environ.get("ALLOW_PUBLIC_LUNA") == "yes":
        import api
        from luna_trial import trial

        api.CAP = 100000
        client = api.Client(output)
        for ex in examples:
            rows = {
                k: [k, r["speaker"], r["recorded"], r["original"]]
                for k, r in ex["messages"].items()
            }
            trial(client, output, ex["id"], 0, ex["payload"], rows)
    for ex in examples:
        log = output / (ex["id"] + "-00.json")
        if log.exists():
            ex["turns"] = json.loads(log.read_text())
    (output / "examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
