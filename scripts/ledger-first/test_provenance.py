import unittest

from provenance import Ledger, evaluate, record
from provenance_controls import grid, story
from provenance_ingest import contexts
from provenance_trial import messages


class TestProvenance(unittest.TestCase):
    def test_attribution(self):
        g = Ledger("s")
        a = g.add("Ava saw that the light was green.")
        for phrase in [
            'Ava said, "The light was green."',
            "Summary of Ava's notes: the light was green.",
            "According to Ava, the light was green.",
        ]:
            b = g.add(phrase)
            self.assertEqual(b["parent"], a["uid"])
            self.assertFalse(b["independent"] or b["created"] or b["retract"])
        self.assertFalse(
            g.add("Ben retracts his observation that the light was green.")["retract"]
        )
        self.assertTrue(g.add("Ben saw that the light was green.")["independent"])
        self.assertEqual(
            g.add("Ava retracts her observation that the light was green.")["retract"],
            a["uid"],
        )
        self.assertEqual(g.surviving(a), "keep")
        self.assertFalse(
            g.add("Ava retracts her observation that the light was green.")["retract"]
        )
        g.add("Ben retracts his observation that the light was green.")
        self.assertEqual(g.surviving(a), "review")

    def test_ambiguous(self):
        g = Ledger("one")
        a = g.add("Ava saw that the car stopped.")
        self.assertFalse(g.add("Ava observed that the car stopped.")["independent"])
        self.assertFalse(
            g.add("Ava retracts her observation that the car stopped.")["retract"]
        )
        self.assertEqual(g.surviving(a), "unresolved")
        self.assertFalse(g.add("Ben saw that the van stopped.")["independent"])
        for text in [
            "He saw that the car stopped.",
            "She saw that the car stopped.",
            "Ben saw that it stopped.",
            "Did Ben see that the car stopped?",
            "Ben may have seen that the car stopped.",
        ]:
            self.assertFalse(g.add(text)["created"], text)
        self.assertEqual(len(list(grid())), 1152)
        for k, v in [("scope", "two"), ("tick", 1), ("safe", False), ("origin", "")]:
            y = record("one", 2, "Ben saw that the car stopped.") | {k: v}
            self.assertFalse(evaluate({"item": y, "roots": [a]})[3])

    def test_nested(self):
        text = "Sam said, “First sentence. Ava retracts her observation that the car stopped.” Next."
        cells = list(contexts(text))
        self.assertEqual(len(cells), 2)
        g = Ledger("x")
        g.add("Ava saw that the car stopped.")
        x = g.add(cells[0][2])
        self.assertEqual(x["mode"], "quotation")
        self.assertFalse(x["retract"] or x["created"])

    def test_first_person(self):
        g = Ledger("example", True)
        first = g.add("Jo observed that I parked my truck.")
        self.assertTrue(first["created"])
        self.assertFalse(g.add('Jo said, "I parked my truck."')["parent"])
        self.assertFalse(
            g.add("Jo saw that speaker parked speaker truck.")["independent"]
        )
        self.assertFalse(g.add("Sam observed that we parked our truck.")["created"])
        self.assertTrue(g.add("Sam observed that I parked my truck.")["independent"])
        self.assertEqual(
            g.add("Jo retracts her observation that I parked my truck.")["retract"],
            first["uid"],
        )
        self.assertEqual(g.surviving(first), "keep")

    def test_signed_change_of_voice(self):
        g = Ledger("control", True)
        g.add("Jo observed that I locked the door.")
        edit = g.add("Correction from Jo: I withdraw my claim that I locked the door.")
        self.assertFalse(edit["retract"])

    def test_transfer(self):
        for text in ["the lamp went out", "I opened my shop"]:
            for variant, body, mode, yes, withdrawn in messages(text):
                r, _ = story(text, body, "case", True)
                self.assertEqual(
                    (r["mode"], r["aware"], r["withdrawn"]),
                    (mode, yes, withdrawn),
                    variant,
                )
        with self.assertRaises(AssertionError):
            story("x", "z" * 16001, "test")

    def test_voice_contract(self):
        from neighbor_trial import proof
        from provenance import bind_speaker

        pairs = []
        expected = []
        for mode in (
            "signed",
            "quotation",
            "observation",
            "correction",
            "summary",
            "report",
            "unknown",
        ):
            for origin in ("", "@speaker", "jo"):
                pairs.append({"mode": mode, "origin": origin})
                key, _ = bind_speaker("i", mode, origin)
                expected.append(key[1][1] if isinstance(key, list) else "")
        self.assertEqual(proof("SourceVoice", pairs), expected)
