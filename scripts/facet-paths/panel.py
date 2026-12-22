"""Authored contrast cases, with supplied query tags to isolate traversal."""

import sys
from collections import Counter
from pathlib import Path

from facets import ARMS, Postings, features, graph
from measure import save

QUERY = features(
    "When did Mara collect the bike in Salem on Friday?",
    {"mara": "person", "bike": "object", "salem": "place", "friday": "date"},
)


def cases():
    # target is repair A. Private identity labels play no part in the search.
    return [
        ("direct", "Mara picked up the bike in Salem on Friday.", "", None, True),
        ("reworded", "The bike was returned Friday.", "", None, True),
        ("separate", "Mara called. The bike was collected.", "", None, True),
        (
            "exchange",
            "It was collected on Friday.",
            "Who collected the bike?",
            "pair",
            True,
        ),
        ("timeline", "The bike is back.", "Mara was waiting.", "timeline", True),
        ("missing_link", "The bike is back.", "Mara was waiting.", None, True),
        ("same_axis", "Bike, bike, bike.", "The bike broke.", "pair", False),
        ("other_place", "Jo took a bus from Salem.", "", "", False),
        ("namesake", "Mara collected another bike in Dover.", "", None, False),
        ("other_event", "Jo collected a van in Salem on Friday.", "", None, False),
        ("topic_change", "I sold a bike.", "Mara moved.", "pair", False),
        (
            "other_day",
            "It arrived on Friday.",
            "The bike belongs to Jo.",
            "timeline",
            False,
        ),
        ("no_local", "It was done.", "Mara and the bike are here.", "pair", False),
        ("disconnected", "The bike came back.", "Mara is in Salem.", None, False),
    ]


def trial(candidate, peer, kind, reverse=False):
    docs = {"candidate": candidate, "peer": peer}
    order = list(reversed(docs)) if reverse else list(docs)
    pairs = [order] if kind == "pair" else []
    streams = [{"ids": order}] if kind == "timeline" else []
    links = graph(set(docs), pairs, streams)
    return Postings({k: docs[k] for k in order}, [QUERY]).query(
        QUERY, {"peer"}, {"candidate"}, links, {"candidate": 1}, {}
    )[0]


def run(out):
    stats = {a: Counter() for a in ARMS}
    rows = []
    for name, c, p, kind, positive in cases():
        q = trial(c, p, kind)
        assert q == trial(c, p, kind, True)
        rows.append(
            dict(case=name, target=int(positive), **{a: int(bool(q[a])) for a in ARMS})
        )
        for a in ARMS:
            stats[a].update(
                targets=int(positive),
                distractors=int(not positive),
                hits=int(positive and bool(q[a])),
                false_leads=int(not positive and bool(q[a])),
            )
    save(out / "cases.csv", rows)
    save(out / "panel.csv", [dict(arm=a, **v) for a, v in stats.items()])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
