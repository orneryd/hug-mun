import unittest

from intact import credit, incomplete, schedules
from intact_police import explain
from intact_score import paired
from prewrite import encode, fill


class IntactTest(unittest.TestCase):
    def test_finish_exact_price(self):
        bank = {"u1": [(0, 7, "bicycle"), (9, 13, "shop")]}
        first = [["u1", 0, 1, 4]]
        need = incomplete(bank, first)
        self.assertEqual(need, {("u1", 0)})
        for budget in (3, 4):
            rows, paid = fill(
                bank, first, ["u1"], {"shop"}, {"shop": 1}, budget=budget, finish=need
            )
            self.assertEqual(
                len(encode(bank, rows)[0]), len(encode(bank, first)[0]) + paid
            )
            self.assertEqual(rows, first if budget == 3 else [["u1", 0, 0, 7]])
        self.assertEqual(incomplete(bank, [*first, ["u1", 1, 0, 4]]), set())

    def test_new_and_prior(self):
        self.assertEqual(
            schedules({1, 3}, [1, 2, 3], [4, 1, 5, 6]),
            ([1, 3, 4, 5, 6], [1, 4, 3, 5, 6]),
        )
        a, b = schedules(set(range(192)), range(192), range(192, 384))
        self.assertEqual(a, list(range(192)))
        self.assertEqual(len(set(b)), 192)
        self.assertEqual(sum(x < 192 for x in b), 96)

    def test_anchor_needed(self):
        words = {1: {"bike", "shop"}, 2: {"bike", "visit"}, 3: {"shop"}, 4: {"visit"}}
        heads = dict.fromkeys(words, 1)

        def score(k):
            return credit(k, words, heads, {"shop", "visit"}, {"shop": 3, "visit": 1})

        self.assertEqual([score(k) for k in words], [3, 4, 3, 1])
        words[2] = {"bike"}
        self.assertEqual(score(2), 0)

    def test_independent_exclusion(self):
        pool = {0: [(v, 0, 0) for v in "abc"], 1: [("b", 0, 0)], 2: [("c", 0, 0)]}
        bad = {(0, 1, 0, 0), (0, 2, 0, 0)}
        self.assertEqual(explain(pool, bad, 0), (set("abc"), {"a"}, [(1, 2)]))
        self.assertEqual(explain(pool, set(), 0), (set("abc"), set("abc"), [()]))
        with self.assertRaises(ValueError):
            explain({0: []}, set(), 0)

    def test_weighted_pair(self):
        pairs = {
            f"{split}-01-1": (False, True) for split in ("100K", "500K", "1M", "10M")
        }
        pairs["1M-01-2"] = (True, False)
        stats = paired(pairs)
        self.assertEqual((stats["wins"], stats["losses"]), (4, 1))
        self.assertEqual(stats["low"], 0.6)
        self.assertEqual(stats["high"], 0.6)


class ReplyTest(unittest.TestCase):
    def test_terms_and_parent(self):
        from intact_replies import replace
        from timeline_axes import keywords

        first = "The bicycle is being repaired at the warehouse across town."
        second = "My bicycle is at the shop."
        text = first + " " + second
        limit = len(first)
        self.assertEqual(
            replace(text, "warehouse", keywords("bicycle"), 0, limit, False),
            (limit + 1, len(text)),
        )
        for q in ("bicycle", "garden"):
            self.assertEqual(
                replace(text, "warehouse", keywords(q), 0, limit, True), (0, limit)
            )
        self.assertEqual(
            replace(text, "", keywords("warehouse"), 0, limit, False), (0, limit)
        )

    def test_replies(self):
        from intact_replies import expand, price
        from timeline_axes import keywords

        text = "A bicycle is now available for collection."
        docs = {f"u{i}": (i, None, "shop", text) for i in (1, 3, 5)}
        links = {f"u{i}": f"a{i + 1}" for i in (1, 3, 5)}
        old = [["u1", "a2", 0, len(text)]]
        result = expand(docs, links, [["u1"], ["u3"]], old, keywords("bicycle"))
        self.assertEqual(result["paired"], old)
        self.assertEqual(result["conservative"], old + [["u3", "a4", 0, len(text)]])
        self.assertEqual(price(old[0]), len(f"[assistant a2 replying to u1] {text}\n"))
        with self.assertRaisesRegex(ValueError, "original link"):
            expand(docs, {}, [["u1"]], old, set())

    def test_attribution(self):
        from intact_audit import diagnose

        docs = {"u1": (1, None, "user", "This is a complete sentence of testimony.")}
        for users, answers, reason in (
            (set(), set(), "user"),
            ({"u1"}, set(), "packing"),
            ({"u1"}, {"a2"}, "complete"),
        ):
            self.assertEqual(
                diagnose(docs, {"u1", "a2"}, users, answers)["first_gap"], reason
            )
        self.assertEqual(diagnose(docs, {"a2"}, set(), set())["first_gap"], "parent")
        self.assertEqual(diagnose(docs, {"a4"}, set(), set())["first_gap"], "format")
