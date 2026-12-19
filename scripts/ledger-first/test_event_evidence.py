"""Synthetic adversarial cases. No benchmark keys or examples."""

import unittest
from itertools import permutations, product

from event_evidence import cited_origin, identity, resolve, signature, specific
from neighbor_trial import proof


def evidence(uid=1, event=1, role=4, stamp=305, fits=False):
    return {"uid": uid, "event": event, "role": role, "stamp": stamp, "fits": fits}


class EventTest(unittest.TestCase):
    def test_identity(self):
        text = "I have a recital at Pine Hall on TARGET"
        self.assertTrue(signature(text))
        self.assertEqual(
            identity(1, 1, text),
            identity(
                1,
                2,
                "Remember that I've got a recital to attend at Pine Hall on TARGET",
            ),
        )
        self.assertNotEqual(identity(1, 1, text), identity(2, 1, text))
        for changed in (
            "We have a recital at Pine Hall",
            "I have a recital at Oak Hall",
            "I have a lecture at Pine Hall",
            "I have a second recital at Pine Hall",
            "I have a jazz recital at Pine Hall",
        ):
            self.assertNotEqual(signature(text), signature(changed + " on TARGET"))
        for weak in (
            "TARGET",
            "I have a meeting on TARGET",
            "I have a weekly meeting in town on TARGET",
            "I spoke at Pine Hall on TARGET with Mara",
        ):
            self.assertNotEqual(identity(1, 1, weak), identity(1, 2, weak))

    def test_modifiers(self):
        ref = "when I plan to host a pottery class"
        self.assertTrue(specific(ref, "I host a pottery class on TARGET"))
        self.assertFalse(specific(ref, "I host a drawing class on TARGET"))
        self.assertFalse(specific("my class", "my class"))

    def test_provenance(self):
        prior = {"a": {"received": 2}}
        report = {"id": "b", "received": 3, "text": "I am quoting a."}
        proposal = {"retained": "1", "proposed": "a"}
        self.assertEqual(cited_origin(report, proposal, prior), "a")
        self.assertEqual(cited_origin(report, proposal, {}), "b")
        self.assertEqual(cited_origin(report | {"received": 1}, proposal, prior), "b")
        self.assertEqual(
            cited_origin(report | {"text": "A car."}, proposal, prior), "b"
        )
        self.assertEqual(cited_origin(report, proposal | {"retained": "0"}, prior), "b")

    def test_conflict(self):
        a = evidence(fits=True)
        self.assertEqual(resolve([a, evidence(2)], True, True, 2), [1, 1, 2])
        self.assertEqual(resolve([a, evidence(2)], False, True, 1), [0, 1, 2])
        for other in (
            evidence(2, role=1),
            evidence(2, stamp=20260305),
            evidence(2, stamp=306),
        ):
            for order in permutations([a, other]):
                self.assertFalse(resolve(order, True, True, 1)[0])
        self.assertEqual(resolve([a, evidence(2, 2)], True, False, 1), [0, 1, 2])
        self.assertEqual(resolve([a, evidence(2, 2)], True, True, 1), [1, 1])
        self.assertEqual(resolve([a, evidence(2, 2)], True, True, 2), [0, 1])

    def test_lean(self):
        cases = []
        for event, role, stamp, fit, group, focus, lead in product(
            (1, 2),
            (1, 2, 4, 5),
            (305, 306, 20260305),
            (True, False),
            (True, False),
            (True, False),
            (1, 2, 3),
        ):
            xs = [evidence(fits=True), evidence(2, event, role, stamp, fit)]
            cases.append({"xs": xs, "group": group, "focus": focus, "lead": lead})
        self.assertEqual(proof("EventEvidence", cases), [resolve(**c) for c in cases])

    def test_diacritics(self):
        from event_spelling import folded

        self.assertTrue(folded("the festival in Bogotá", "the festival in Bogota"))
        self.assertTrue(folded("the festival in Bogota", "the festival in Bogotá"))
        self.assertFalse(folded("the festival in Bogotá", "the festival in Brasília"))
