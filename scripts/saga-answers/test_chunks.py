import json
import unittest
from collections import defaultdict

from contract_panel import scenarios

from chunks import chunks, packet, tracks
from decision import present
from handoff import envelope, pack
from present import response, standalone


def example():
    rows = {}
    for key, text, links in [
        ("u1", "I plan to get the bike back on Friday.", []),
        ("u3", "The shop says the bike is ready.", ["u5"]),
        ("a4", "Did they mean ready for pickup?", []),
        ("u5", "The mechanic says the bike still needs a chain.", ["u3"]),
    ]:
        frames = (
            [[0, len(text), 2, 6, "plan", [0, 1], [18, 22], ["modal_cue"]]]
            if key == "u1"
            else []
        )
        r = envelope(key, text, frames, [], links)
        r.update(recorded=None, speaker="user" if key.startswith("u") else "assistant")
        rows[key] = r
    stream = tracks([{"role": "object", "form": "bike", "ids": ["u1", "u3", "u5"]}])
    query = {
        "scope": "example",
        "question": "When will I get the bike back?",
        "event_gap": "unresolved",
        "passages": [packet(rows[k], {"bike"}, stream[k]) for k in ["u3", "a4"]],
        "reply_pairs": [["u3", "a4"]],
    }
    return response(
        query, rows.__getitem__, defaultdict(list, {"u1": [[31, 37, "weekday"]]})
    )


class TestPassage(unittest.TestCase):
    def test_linked_accounts(self):
        data = json.loads(pack(example()))
        self.assertEqual(set(standalone(data)), {"u1", "u3", "a4", "u5"})
        self.assertIn(["u3", "check_accounts", "u5"], data["links"])
        src = {r["id"]: r for r in data["sources"]}
        self.assertEqual(src["u1"]["observations"][0][2], "Friday")
        self.assertEqual(src["u1"]["action_candidates"][0][4], "bike")
        self.assertIsNone(src["u1"]["occurrence_time"])
        self.assertEqual(data["completeness"], "unknown")
        self.assertIn("needs a chain", src["u5"]["quote"])
        data["sources"].pop()
        with self.assertRaises(AssertionError):
            standalone(data)

    def test_spans(self):
        for text in ["", "a" * 2033, "👋\nA. Word " * 350]:
            self.assertEqual("".join(text[l:r] for l, r in chunks(text)), text)

    def test_conditional_conflict(self):
        _, rows, q, *_ = next(r for r in scenarios() if r[0] == "opposed")
        result = present(rows, q, open_bindings=["a", "b"])
        self.assertEqual(result["conditional_issue"]["status"], "contradiction")
        self.assertEqual(result["values"], [])
        self.assertEqual(result["next"], "review_original")


if __name__ == "__main__":
    unittest.main()
