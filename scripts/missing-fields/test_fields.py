"""Synthetic boundary probes for report scope, missing cues and scoring."""

import unittest

from fields import cues, expand, propose, request
from score_fields import target, values


def rows(*texts):
    return [[0, len(t), t, "O", False, []] for t in texts]


class FieldTests(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(
            request("How many weeks after the inspection?"), {"when", "amount"}
        )
        self.assertEqual(request("What is the plate?"), {"identifier"})
        self.assertFalse(request("Who called Mara?"))
        self.assertIn("when", cues("Monday at 8:40."))
        self.assertIn("identifier", cues("Blue sedan Q7M."))

    def test_no_missing_field(self):
        bank = {"u1": rows("The rim cost 42.", "The tire cost 21.")}
        links = {"u1": [[1, 0, "term", 0]]}
        self.assertFalse(
            propose(
                bank, links, [["u1", 0, 0, 16]], {"amount"}, {"cost"}, {}, {"u1": 1}
            )
        )

    def test_visible_slice_and_both_directions(self):
        for j in (0, 1):
            bank = {"u1": rows("The rim cost 42.", "The tire cost 21.")}
            links = {"u1": [[1, 0, "term", 1]]}
            result = propose(
                bank, links, [["u1", j, 0, 12]], {"amount"}, {"cost"}, {}, {"u1": 1}
            )
            self.assertEqual(result["u1"][:2], (j, 1 - j))
            self.assertEqual(result["u1"][-1], 1)

    def test_unlinked_hidden_or_no_field(self):
        bank = {"u1": rows("The rim broke.", "Mara checked the rim.", "It cost 42.")}
        links = {"u1": [[1, 0, "term", 0], [2, 1, "term", 0]]}
        self.assertFalse(
            propose(bank, links, [["u1", 0, 0, 14]], {"amount"}, {"rim"}, {}, {"u1": 1})
        )

    def test_source_and_question_exclusions(self):
        cited = values(
            {"u1": rows("Cost 21 then 42."), "u2": rows("Extra 99.")}, {"u1"}
        )
        self.assertEqual(target(["21, 42, 42 and 99"], "Was 21 paid?", cited), {"42"})
        self.assertFalse(target(["2"], "", cited))


class SourceTests(unittest.TestCase):
    def test_new_edges_read_only(self):
        bank = {
            "u1": rows(
                "Rim broke.", "Note.", "Later.", "The repair cost 42.", "A second note."
            ),
            "u2": rows("Other car."),
        }
        bank["u1"][3][4] = True
        links = {"u1": [[1, 0, "term", 0]], "u2": []}
        enlarged = expand(bank, links, [["u1", 0, 0, 10]])
        self.assertEqual(links, {"u1": [[1, 0, "term", 0]], "u2": []})
        self.assertEqual(list(enlarged), ["u1"])
        self.assertEqual(enlarged["u1"][0], [1, 0, "term", 0])
        self.assertIn([3, 0, "source", 1], enlarged["u1"])
        self.assertIn([4, 0, "source", 0], enlarged["u1"])
        self.assertTrue(bank["u1"][3][4])

    def test_nearest_tie(self):
        bank = {"u1": rows("First.", "Second.", "Third.")}
        enlarged = expand(bank, {"u1": []}, [["u1", 2, 0, 6], ["u1", 0, 0, 6]])
        self.assertEqual(enlarged, {"u1": [[1, 0, "source", 0]]})


class ProtectionTest(unittest.TestCase):
    def test_preserve_or_decline(self):
        from offer import pack
        from prewrite import encode

        bank = {"u1": rows("Repair.", "It took 2 days.", "Invoice number 8493411.")}
        old = [["u1", i, 0, len(bank["u1"][i][2])] for i in [0, 2]]
        limit = len(encode(bank, old)[0])
        args = (bank, old, [("u1", 0, 1)], set(), {}, {"u1": 0}, limit, True)
        before, used = pack(*args)
        self.assertTrue(used)
        self.assertNotIn(old[1], before)
        self.assertEqual(pack(*args, retain={("u1", 2)}), (old, []))
