import unittest
from copy import deepcopy

from epoch_ingest import FIXTURES, extract
from span_history import topics
from span_select import sentence
from span_trial import anchor, challenges, evaluate, exact, make, quote


class Grounded(unittest.TestCase):
    def test_quotes(self):
        text = "I’m here. May 4, 2024. More."
        q = quote(text, "May 4, 2024.", "May 4, 2024")
        self.assertTrue(exact(q))
        for k in ("text", "marker", "left", "right", "source"):
            self.assertFalse(exact(q | {k: "?"}), k)
        self.assertFalse(exact(quote(text, "", "")))
        self.assertFalse(exact(quote(text, "May 4, 2024!", "May 4")))
        self.assertEqual(sentence(text, "May 4"), "May 4, 2024.")
        self.assertEqual(sentence(text, "April"), "")

    def test_entity(self):
        self.assertEqual(
            anchor("They began testing on 2024-05-01", "2024-05-01"), ("", "")
        )
        self.assertEqual(
            anchor("Aster ended drafting on 2024-05-01", "2024-05-01"),
            ("Aster", "end/drafting"),
        )
        self.assertEqual(
            anchor("Aster will begin drafting on 2024-05-01", "2024-05-01"), ("", "")
        )

    def test_identical_claim_different_histories(self):
        cases = list(challenges())
        self.assertEqual(len(cases), 19)
        for label, c, ok in cases:
            with self.subTest(label=label):
                self.assertEqual(bool(evaluate(c)[1]), ok)
                self.assertEqual(
                    bool(evaluate(c | {"history": []})[1]), ok or bool(c["history"])
                )

    def test_as_of(self):
        text = FIXTURES[0]
        r = extract("world", 5, text)
        c = make(r, 5, text, text, [text, text, "Project Red", "D"], [])
        ok, stop = evaluate(c)
        self.assertTrue(ok)
        self.assertEqual(stop, r["day"] + 14)
        old = deepcopy(c)
        c["history"].append(
            {
                "scope": "world",
                "turn": 4,
                "entity": c["entity"],
                "boundary": "start/testing",
                "day": r["day"] - 1,
                "stop": 0,
            }
        )
        self.assertEqual(evaluate(c), [True, None])
        self.assertEqual(evaluate(old), [True, stop])
        c["history"][0]["turn"] = 6
        self.assertEqual(evaluate(c), [True, stop])
        c["axis"]["status"] = "P"
        self.assertEqual(evaluate(c), [True, None])

    def test_event_bounds(self):
        events = {3: [{"offset": 2, "stop": 7, "quote": "today", "occurred": "o"}]}
        self.assertEqual(topics(events, 3, "a today?", "today"), {"o"})
        for m in ("today?", "a today", "yesterday"):
            self.assertFalse(topics(events, 3, "a today?", m))
        self.assertFalse(topics(events, 3, "a today? today", "today"))
        self.assertFalse(topics(events, 4, "a today?", "today"))
