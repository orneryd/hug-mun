import unittest

from bound_search import display
from fragment import read
from relation import aligned, bind
from supplemental import interleave


class Controls(unittest.TestCase):
    def test_matching_role(self):
        action = [[3, 6, "pay"]]
        actor = [[0, 2, "jo"]]
        role = {"action": action, "actor": actor}
        self.assertEqual(aligned([role], role), 2)
        self.assertEqual(aligned([role], {"action": action, "recipient": actor}), 1)
        self.assertEqual(
            aligned([role], {"action": [[0, 4, "sell"]], "actor": actor}), 0
        )
        pronoun = {"action": action, "actor": [[0, 3, "she"]]}
        self.assertEqual(aligned([pronoun], pronoun), 1)

    def test_complement_warnings(self):
        tokens = [
            [0, 4, "plan", "VERB", "ROOT", 0, "VB"],
            [5, 2, "to", "PART", "aux", 2, "TO"],
            [8, 3, "pay", "VERB", "xcomp", 0, "VB"],
            [12, 1, "5", "NUM", "dobj", 2, "CD"],
        ]
        x = ["u1", 14, 15, "money", "5", [], False, [], 2, 15, "5"]
        info = bind(x, tokens, "  plan to pay 5")
        self.assertIn("planned", info["flags"])
        self.assertEqual(info["warnings"], [["planned", 2, 6]])
        self.assertEqual(info["roles"]["action"], [[10, 13, "pay"]])
        self.assertNotIn("actor", info["roles"])

    def test_alternatives(self):
        text = "first A and first B"

        def token(start):
            return [
                "u1",
                start,
                start + 1,
                "identifier",
                None,
                None,
                None,
                None,
                None,
                None,
                text[start],
            ]

        result = read(text, [token(6), token(18)], set(), 5)
        self.assertTrue(result["conflict"])
        self.assertEqual(result["pattern"], "?????")
        self.assertIsNone(result["decision"])
        self.assertEqual(read(text, [token(6)], {"A"}, 5)["pattern"], "?????")
        ambiguous = "first or last Y"
        row = token(6)
        row[1:3] = [14, 15]
        row[-1] = "Y"
        self.assertEqual(read(ambiguous, [row], set(), 5)["pattern"], "?????")

    def test_short_page_and_deduplication(self):
        self.assertEqual(interleave([1, 2], [4, 3], [3, 4, 5]), [1, 2, 4, 3, 5])
        self.assertEqual(
            interleave(list(range(14)), [15, 16], [15])[:12], list(range(12))
        )

    def test_short_page_does_not_hide_challenge(self):
        links = {"u2": [["u6", "fee"]]}
        result = {
            "ranking": {"bound": [0, 1]},
            "signals": {"0": [], "1": []},
            "disputes": links,
        }
        values = [["u1", 0, 1, "USD", "5"], ["u2", 0, 1, "USD", "4"]]
        frames = [{"source": r[0], "span": [0, 1], "clause": [0, 1]} for r in values]
        texts = {"u1": "5", "u2": "4"}
        page = display(result, values, frames, texts, limit=1)
        self.assertEqual(page["report_challenges"], links)
        self.assertIsNone(page["decision"])
        other = display(result, values, frames, texts, offset=page["next_offset"])
        self.assertEqual(other["rows"][0]["quote"], "4")
        self.assertIsNone(other["next_offset"])
        with self.assertRaises(ValueError):
            display(result, values, frames, texts, offset=-1)
