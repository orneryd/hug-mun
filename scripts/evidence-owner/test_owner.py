import unittest

from owner_rank import exchange, extract, merit, owner, question, side


def evaluate(q, p, r, arm="owner"):
    query = question(q)
    left, right = [side(query, extract(t, query.words)) for t in (p, r)]
    return merit(query.role, left, right, arm)


class Tests(unittest.TestCase):
    def test_owner(self):
        for q, expected in [
            ("What did I ask about the chain?", "user"),
            ("Which tire did you recommend for my bike?", "reply"),
            ("What did I propose and what did you suggest?", "both"),
            ("Who fixed the chain?", "unknown"),
            ("What were our repair options?", "both"),
            ("What did I say about “your advice”?", "user"),
        ]:
            self.assertEqual(owner(q), expected, q)

    def test_left(self):
        self.assertFalse(
            evaluate(
                "What did I ask about the bike chain?",
                "Repair costs?",
                "The bike chain broke.",
            )
        )

    def test_reply(self):
        self.assertTrue(
            evaluate(
                "What did you recommend for the bike chain?",
                "Any tips?",
                "Clean the bike chain.",
            )
        )

    def test_both(self):
        self.assertFalse(
            evaluate(
                "What were our repair options?",
                "Where is it?",
                "Repair options followed.",
            )
        )
        self.assertTrue(
            evaluate(
                "What were our repair options?",
                "Need a repair.",
                "Repair options followed.",
            )
        )

    def test_split(self):
        self.assertFalse(
            evaluate(
                "When was the bicycle actually repaired?",
                "bicycle",
                "The bicycle was repaired. Lunch on Monday.",
            )
        )
        self.assertFalse(
            evaluate(
                "When was the bicycle actually repaired?",
                "bicycle",
                "The bicycle will be repaired Monday.",
            )
        )
        self.assertTrue(
            evaluate(
                "When was the bicycle actually repaired?",
                "bicycle",
                "The bicycle was repaired Monday.",
            )
        )

    def test_wrong_role_and_quote(self):
        self.assertFalse(evaluate("Which bike chain?", "bike", "Which bike chain?"))
        self.assertFalse(evaluate("Which bike chain?", "bike", "> A bike chain."))

    def test_full_charge(self):
        q = question("Which bike chain?")
        sides = {
            k: (side(q, []), side(q, extract(t, q.words)))
            for k, t in enumerate(["news", "bike chain"])
        }
        for free in range(6):
            for limit in range(6):
                for keep in (True, False):
                    take, drop, *_ = exchange(
                        "owner",
                        q.role,
                        sides,
                        {1},
                        {0},
                        {0} if keep else set(),
                        {0: 2, 1: 5},
                        free,
                        set(),
                        {0: 1, 1: 2},
                        {},
                        limit,
                    )
                    self.assertEqual(
                        bool(take), limit >= 5 and free + (0 if keep else 2) >= 5
                    )
                    if keep:
                        self.assertFalse(drop)
