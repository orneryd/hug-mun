"""Offline tests. No API calls."""

import unittest

from evaluate import combine, serialize, source_order, validated


class ProposalTests(unittest.TestCase):
    def test_rules_first_is_not_source_order(self):
        text = "My bike broke. The lamp is fixed. The bike is secondhand."
        mixed = ["lamp:fixed", "bike:broken", "bike:used"]
        facts = [
            {"item": "bike", "state": "used", "correction": False, "quote": "The bike is secondhand."},
            {"item": "bike", "state": "broken", "correction": False, "quote": "My bike broke."},
        ]
        self.assertEqual(source_order(text, mixed, facts), ["bike:broken", "lamp:fixed", "bike:used"])
        self.assertEqual(
            source_order(text, mixed, list(reversed(facts))), ["bike:broken", "lamp:fixed", "bike:used"]
        )
        self.assertEqual(source_order(text, ["lamp:fixed"], []), [None, "lamp:fixed", None])

    def test_checks(self):
        f = {"item": "bike", "state": "fixed", "correction": False, "quote": "It is fixed."}
        self.assertEqual(validated("It is fixed.", [f]), [])
        self.assertEqual(validated("The bike is broken.", [dict(f, quote="The bike is fixed.")]), [])
        self.assertEqual(
            combine(["bike:broken"], ["bike:fixed", "bike:used"]), ["bike:broken", "bike:used"]
        )
        self.assertEqual(combine([], ["bike:broken", "bike:fixed"]), [])
        with self.assertRaises(ValueError):
            serialize(["bike:unknown"])
