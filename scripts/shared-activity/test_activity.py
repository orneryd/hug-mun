import unittest

from activities import bridge, describe, index_tasks, neighbors, tasks
from closure import Scope
from read_activity import extend


class ActivityTest(unittest.TestCase):
    def test_roles_are_nonexclusive(self):
        self.assertEqual(
            describe("Please include an example.", True, True),
            ["reply", "instruction", "example", "action"],
        )
        self.assertEqual(
            describe("Then follow it.", False, False), ["instruction", "dependent"]
        )

    def test_reply_and_example(self):
        blocks = [["ask", "show", "act"], ["new"]]
        terms = {
            "ask": {"gear"},
            "reply": {"blue", "cable"},
            "show": {"item"},
            "act": {"blue", "cable"},
            "new": {"blue", "cable"},
        }
        tags = {k: [] for k in terms}
        tags["show"] = ["example"]
        self.assertEqual(
            tasks(blocks, terms, tags, {"ask": "reply"}),
            [["ask", "reply", "show", "act"], ["new"]],
        )

    def test_resume_previous_task(self):
        terms = {
            "a": {"blue", "bike"},
            "b": {"other"},
            "c": {"blue", "bike"},
            "d": set(),
        }
        tags = {"a": [], "b": [], "c": [], "d": ["dependent"]}
        self.assertEqual(
            tasks([list(terms)], terms, tags, {}), [["a", "c", "d"], ["b"]]
        )

    def test_instruction_requires_overlap(self):
        terms = {"a": {"t"}, "b": {"t"}, "c": {"other"}}
        tags = {k: ["instruction"] for k in terms}
        self.assertEqual(tasks([list(terms)], terms, tags, {}), [["a", "b"], ["c"]])

    def test_no_transitive_fusion(self):
        terms = [{"blue", "car"}, {"blue", "car", "gear", "tire"}, {"gear", "tire"}]
        post = index_tasks([[i] for i in range(3)], terms)
        self.assertEqual(bridge({0}, post, terms), {0, 1})

    def test_no_borrowing_or_double_count(self):
        terms = {"a": {"site"}, "a2": {"site"}, "b": {"digit"}, "c": {"site", "digit"}}
        post = index_tasks([["a", "a2"], ["b"], ["c"]], terms)
        self.assertEqual(
            bridge({0, 1}, post, [{"site"}, {"digit"}, {"site", "digit"}]), {0, 1}
        )

    def test_nearest_by_size(self):
        pool = [{4, 5}, {2}, {7, 8}, {1, 3}]
        self.assertEqual(
            neighbors(pool, {7, 8, 2}, {0}, {i: i for i in range(9)}), {1, 3, 2}
        )
        with self.assertRaises(AssertionError):
            neighbors(pool, {4}, {0}, {i: i for i in range(9)})

    def test_protect_prior_and_conflicting_source(self):
        class Index:
            def __init__(self):
                self.pos = {k: i for i, k in enumerate("abcdefg")}

            def routes(self, seeds):
                return seeds | {"c"}, seeds | {"c", "e"}

        scope = Scope(
            list("abcdefg"), [("b", "a")], {"c": ["c", "d"], "d": ["c", "d"]}, {}
        )
        arms = extend(Index(), scope, [["e", "f"]], {"g"}, {"a"})
        self.assertEqual(arms["direct"], set("gab"))
        self.assertEqual(arms["local"], set("gabcd"))
        self.assertEqual(arms["activity"], set("abcdefg"))
        self.assertEqual(len(arms["near"]), 7)


if __name__ == "__main__":
    unittest.main()
