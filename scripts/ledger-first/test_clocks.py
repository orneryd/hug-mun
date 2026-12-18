"""Synthetic adversarial cases for the two-clock projection."""

import unittest
from datetime import date

from clock_dates import FIX, dates, unique
from clock_graph import project, req
from clock_read import neighbors
from dual_graph import gate


def event(t, text, topic="bike"):
    return {
        "id": f"e{t}.0",
        "topic": topic,
        "field": "status",
        "action": "repair",
        "scope": "control",
        "turn": t,
        "day": unique(dates(text)),
        "correction": bool(FIX.search(text)),
        "text": text,
    }


class ClockTests(unittest.TestCase):
    def test_dates(self):
        epoch = date(2024, 2, 29).toordinal()
        for text in (
            "Feb. 29th, 2024",
            "29 February 2024",
            "2024-02-29",
            "Today is March 1, 2024. Yesterday it broke.",
            "Today’s date is 2024-03-02. Two repairs 2 days ago.",
        ):
            self.assertEqual(unique(dates(text)), epoch, text)
        for text in (
            "yesterday",
            "February 29, 2023",
            "March 2",
            "02/04/2024",
            "2024-01-01 or 2024-02-01",
            "Time anchor of 2024-04-01",
            "Today is 2024-01-01. Tomorrow.",
            "Today is 2024-02-02. Today is 2024-02-03. Yesterday.",
        ):
            self.assertIsNone(unique(dates(text)), text)

    def test_track(self):
        candidates = [
            event(1, "The bike was repaired on June 7, 2024."),
            event(2, "I tried a repair on 2024-06-04."),
            event(3, "Another repair on 2024-06-04."),
            event(4, "Correction, the repair failed on 2024-06-04."),
            event(5, "Correction, the repair failed on 2024-06-04.", "car"),
            event(6, "The repair succeeded on 2024-06-04.", "car"),
            event(7, "Correction, the repair partly worked on 2024-06-04."),
        ]
        with gate("clocks") as apply:
            rows = project(candidates, apply)
            self.assertEqual(
                [(r["turn"], r["revises"]) for r in rows],
                [(1, ""), (2, ""), (4, "e2.0"), (6, ""), (7, "e4.0")],
            )
            xs = [r for r in rows if r["topic"] == "bike"]
            day = xs[1]["day"]
            requests = [req(xs[1], xs, day, k) for k in range(8)]
            self.assertEqual(
                [r[1][1][1] for r in apply(requests)],
                [[], [], ["e2.0"], ["e2.0"], ["e4.0"], ["e4.0"], ["e4.0"], ["e7.0"]],
            )
            self.assertEqual(apply([req(xs[1], xs)])[0][1][0], ["e1.0"])
            for patch in (
                {"field": "cost"},
                {"action": "paint"},
                {"turn": 4},
                {"revises": "e2.0"},
                {"correction": False},
                {"scope": "elsewhere"},
                {"action": ""},
            ):
                self.assertFalse(apply([req(xs[-1] | patch, xs[:-1])])[0][0], patch)

    def test_one_hop(self):
        graph = {
            "report": [["a", "b"], ["b", "c"]],
            "arcs": [
                ["PRECEDES", "a", "c"],
                ["PRECEDES", "c", "b"],
                ["SUPERSEDES", "d", "a"],
            ],
        }
        spans = {k: {"Turn": i} for i, k in enumerate("abcd")}
        self.assertEqual(
            neighbors(graph, {"a"}, spans),
            {"day": {"c"}, "report": {"b"}, "combined": {"c", "d"}, "revision": {"d"}},
        )
        self.assertEqual(neighbors(graph, {"d"}, spans)["revision"], {"a"})
        self.assertEqual(neighbors(graph, set(spans), spans)["combined"], set())
        spans["a"] = spans["c"]
        self.assertEqual(neighbors(graph, {"a"}, spans)["day"], set())
