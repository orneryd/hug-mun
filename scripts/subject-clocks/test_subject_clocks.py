import unittest
from itertools import product

from date_roles import compare, dates, query, relation, status
from fiction_clocks import clocks


class DateRoles(unittest.TestCase):
    def test_range_position(self):
        a = query(
            "What did I discuss about the bike from May 1, 2026 to July 31, 2026?"
        )
        b = query(
            "From 2026-05-01 through 2026-07-31 what did I discuss about the bike?"
        )
        self.assertEqual(a, b)
        self.assertIn("bike", a.subject)
        self.assertEqual(a.axis, "report")
        self.assertEqual(
            a.subject,
            query(
                "What did I discuss about the bike between 2021-01-01 and 2022-02-02?"
            ).subject,
        )

    def test_missing_dates(self):
        for text in (
            "bike from May to June",
            "bike from 2020-02-30 to 2021-02-21",
            "from 2020-02-01 to 2021-01-02",
            "bike from 2020-02-01 to 2019-01-01",
            "bike from 2020-02-01 to 2020-03-02 on 2020-03-05",
        ):
            self.assertIsNone(query(text))

    def test_mention_and_event(self):
        question = " between May 1, 2024 and May 31, 2024?"
        report = query("I mentioned the bike" + question)
        event = query("I repaired the bike" + question)
        text = "Today is June 4, 2024. I repaired the bike on May 31, 2024."
        rows = list(dates(text))
        self.assertEqual(
            [text[a:b] for _, _, a, b, _ in rows], ["June 4, 2024", "May 31, 2024"]
        )
        self.assertEqual(status(report, rows), "outside")
        self.assertEqual(status(event, rows), "inside")
        self.assertEqual(status(event, rows[:1]), "unknown")
        self.assertEqual(status(report, rows[1:]), "unknown")
        self.assertEqual(status(query("My bike" + question), rows), "unknown")
        self.assertEqual(status(query("I moved the boat" + question), rows), "unknown")
        self.assertEqual(
            status(query("I repaired the boat" + question), rows), "unknown"
        )
        self.assertEqual(
            status(event, rows + list(dates("I repaired the bike on May 1, 2024."))),
            "multiple",
        )
        self.assertEqual(status(event, rows + rows), "inside")

    def test_not_observed(self):
        for text in (
            "Did I finish on May 1, 2024?",
            "I may have arrived on May 1, 2024.",
            "I may have repaired the bike on May 1, 2024.",
            "I arrived on May 1.",
            "I planned to have the bike repaired on May 1, 2024.",
            "The bike was not repaired on May 1, 2024.",
            "It was repaired on May 1, 2024 or May 2, 2024.",
        ):
            self.assertFalse(list(dates(text)))

    def test_closed_intervals(self):
        intervals = [(a, b) for a, b in product(range(5), repeat=2) if a <= b]
        for left, right in product(intervals, repeat=2):
            possible = {
                (a > b) - (a < b)
                for a in range(left[0], left[1] + 1)
                for b in range(right[0], right[1] + 1)
            }
            self.assertEqual(
                compare(left, right),
                next(iter(possible)) if len(possible) == 1 else None,
            )
        with self.assertRaises(ValueError):
            compare((5, 3), (2, 2))

    def test_late_arrival(self):
        late = clocks({"basis": "stated", "minute": 1}, 20)
        other = clocks({"basis": "approximate", "minute": 5}, 6)
        self.assertEqual(relation("event", late, other), -1)
        self.assertEqual(relation("report", late, other), 1)
        self.assertIsNone(relation("unknown", late, other))
        self.assertIsNone(
            relation("event", clocks({"minute": None, "basis": "unknown"}, 21), other)
        )
