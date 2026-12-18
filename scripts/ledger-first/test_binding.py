"""Constructed controls for the executable gate and the independent host parser."""

import unittest
from datetime import date

from binding_ingest import facts, req
from dual_graph import gate
from property_ingest import features


def make(text):
    a = {
        "actor": "",
        "target": "",
        "subject": "service",
        "recorded": 3,
        "occurrence": "happened",
        "intent": "report",
    }
    row = features(text, a)
    return list(facts("demo", "first", a, row, text))


class TestBinding(unittest.TestCase):
    def test_measure(self):
        cases = [
            ("Latency is 180ms.", "latency", "s", "0.18"),
            ("Latency is 0.18 seconds.", "latency", "s", "0.18"),
            ("It has 3 shards to improve throughput.", "count/shards", "count", "3"),
            ("We achieved 78% precision.", "precision", "ratio", "0.78"),
            ("Budget is €120.", "budget", "EUR", "120"),
            ("Throughput is 150 requests/s.", "throughput", "requests/s", "150"),
        ]
        with gate("binding") as apply:
            for text, key, unit, value in cases:
                (f,) = make(text)
                self.assertEqual(
                    (f["metric"], f["unit"], f["value"]), (key, unit, value)
                )
                self.assertEqual(apply([req(f)]), [[True, [True, [False, False]]]])

    def test_counterexamples(self):
        examples = [
            "I set a goal for accuracy of 40%.",
            "I mentioned progress on October 18.",
            "Version 2.4 for latency.",
            "Latency was 70 kg.",
            "Precision was 8 ms.",
            "Budget is 40%.",
            "Cost was not $20.",
            "If the price is $20.",
            "I expect 40% accuracy.",
            "I measured 40% of the criteria for accuracy.",
            "Throughput improved by 8%.",
            "Accuracy increased by 30%.",
            "Previously 2 kg weight.",
            "I will pay a price of €15.",
            "The latency was 70 seconds for throughput.",
        ]
        with gate("binding") as apply:
            for text in examples:
                values = make(text)
                self.assertTrue(values)
                if text == examples[-1]:
                    self.assertEqual(values[0]["metric"], "latency")
                    continue
                self.assertFalse(
                    any(x[0] for x in apply([req(f) for f in values])), text
                )

    def test_clocks(self):
        day = date(2026, 2, 1).toordinal()
        a = make("Latency was 100ms valid from 2026-01-01 until 2026-02-01.")[0]
        b = make("Latency is 150ms since 2026-02-01.")[0] | {
            "source": "next",
            "report": 4,
            "revises": "first",
        }
        with gate("binding") as apply:
            results = apply(
                [
                    req(a, day - 1),
                    req(a, day),
                    req(b, day, 3),
                    req(b, day, 4, a),
                    req(b, day - 1),
                    req(a | {"first": day + 1}),
                    req(b | {"first": 0}, day),
                    req(b | {"revises": ""}, day, 4, a),
                ]
            )
            self.assertEqual(
                [r[1][0] for r in results],
                [True, False, False, True, False, False, False, True],
            )
            self.assertEqual(
                [r[1][1][1] for r in results],
                [False, False, False, True, False, False, False, False],
            )

    def test_conflicting_slots(self):
        a = make("Latency was 100 ms.")[0] | {"first": 1}
        b = a | {"source": "second", "value": "0.2", "report": 5}
        with gate("binding") as apply:
            rows = apply(
                [
                    req(b | patch, 3, 6, a)
                    for patch in (
                        {},
                        {"subject": "different"},
                        {"scope": "elsewhere"},
                        {"metric": "duration"},
                        {"value": a["value"]},
                        {"subject": ""},
                        {"first": 4},
                        {"report": 7},
                        {"unit": "ratio"},
                        {"source": "first"},
                    )
                ]
            )
            self.assertEqual([r[1][1][0] for r in rows], [True] + [False] * 9)

    def test_linked_source_identity(self):
        from binding_panel import candidates

        rows = [
            {"Source": "e2.0", "Promoted": True, "Reads": 3},
            {"Source": "e2.0", "Promoted": False, "Reads": 1},
            {"Source": "e4.0", "Promoted": False, "Reads": 1},
        ]
        self.assertEqual(candidates(rows, ["e4.0"]), {"e2.0": 1})
        self.assertEqual(candidates(rows[::-1], []), {"e2.0": 1, "e4.0": 0})

    def test_dated_bonus_uses_valid_day_and_report_turn(self):
        from binding_replay import bonuses

        f = make("Latency was 90ms valid from 2026-01-01 until 2026-02-01.")[0]
        values = {"first": [[f, True, True]]}
        with gate("binding") as apply:
            for day, report, visible in [
                ("2025-12-31", 3, False),
                ("2026-01-01", 3, True),
                ("2026-01-31", 2, False),
                ("2026-02-01", 4, False),
            ]:
                raw, timed, dated = bonuses(
                    "What was latency on " + day + "?", values, {"first"}, report, apply
                )
                self.assertTrue(dated)
                self.assertEqual(raw, {"first": 3})
                self.assertEqual(bool(timed), visible)

    def test_invalid_measurement_does_not_promote(self):
        f = make("Latency is 50ms.")[0]
        with gate("binding") as apply:
            for patch in [
                {"relation": "count"},
                {"unit": "count"},
                {"metric": "count/items"},
                {"direct": False},
                {"exact": False},
                {"scope": ""},
                {"source": ""},
                {"report": 0},
            ]:
                self.assertEqual(
                    apply([req(f | patch)]), [[False, [False, [False, False]]]]
                )


class TestIngestRegression(unittest.TestCase):
    def test_rates_or_abstention(self):
        with gate("binding") as apply:
            for text, want in [
                (
                    "Handling 150 tags/sec with 100ms latency.",
                    [("throughput", "tags/s", "150"), ("latency", "s", "0.1")],
                ),
                (
                    "I'm managing 300 updates/sec with 1.2KB data per update.",
                    [("throughput", "updates/s", "300")],
                ),
                (
                    "Processing 35 events per minute.",
                    [("throughput", "events/min", "35")],
                ),
                ("Processing 35 events per device.", []),
                ("Docker 24.0.7 containers log to ELK.", []),
                ("API 500 errors were investigated.", []),
                ("HTTP 404 errors occurred.", []),
                ("We counted 500 errors.", [("count/errors", "count", "500")]),
                ("I am aiming for 80% calm within 3 weeks.", []),
                ("Proposing 5 tiers to improve recovery time by 25%.", []),
                ("We provisioned 5 tiers.", [("count/tiers", "count", "5")]),
            ]:
                with self.subTest(text=text):
                    fs = make(text)
                    decisions = apply([req(f) for f in fs])
                    self.assertEqual(
                        [
                            (f["metric"], f["unit"], f["value"])
                            for f, v in zip(fs, decisions, strict=True)
                            if v[0]
                        ],
                        want,
                    )
