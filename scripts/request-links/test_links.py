import unittest
from collections import Counter
from types import SimpleNamespace

from read_slot import words

from align import align, earlier, parts
from reach import evidence
from select_links import orders, postings, validate


class LinkTests(unittest.TestCase):
    def test_two_activities(self):
        text = "Can you compare bicycle tires and explain brake adjustment?"
        answer = "The bicycle tires vary in price. Brake adjustment takes practice."
        requests = [("u1", *p) for p in parts(text, True)]
        self.assertEqual(len(requests), 2)
        hits = list(align(requests, list(parts(answer, False)), False))
        self.assertEqual(len(hits), 2)
        self.assertEqual(
            [answer[l:h].strip() for _, _, _, l, h, _, _ in hits],
            ["The bicycle tires vary in price.", "Brake adjustment takes practice."],
        )
        self.assertEqual(
            [text[l:h] for _, l, h, *_ in hits],
            ["Can you compare bicycle tires", "explain brake adjustment?"],
        )

    def test_cannot_infer_success(self):
        requests = [("u1", *p) for p in parts("Please repair the bicycle.", True)]
        answer = "The bicycle was never repaired. Can the bicycle be repaired?"
        candidates = list(align(requests, list(parts(answer, False)), False))
        self.assertEqual(len(candidates), 1)
        l, h = candidates[0][3:5]
        self.assertIn("never", answer[l:h])

    def test_stronger_nonlocal(self):
        r = [("u", 0, 5, {"dog"})]
        candidates = [(0, 8, {"dog", "cat"})]
        self.assertTrue(list(align(r, candidates, False)))
        self.assertFalse(list(align(r, candidates, True)))
        self.assertFalse(list(align(r, [(0, 3, {"dog"})], False)))

    def test_no_assumed_request(self):
        self.assertFalse(list(parts("A silver bicycle arrived yesterday.", True)))
        self.assertFalse(list(parts("Was it the green bicycle?", False)))

    def test_scope(self):
        r = SimpleNamespace(
            keys=list("abcde"), episode=dict(zip("abcde", [1, 2, 2, 2, 2], strict=True))
        )
        idx = {"paths": {"d": ["a", "e", "b"]}, "challenges": {"d": ["b", "c"]}}
        positions = {k: i for i, k in enumerate(r.keys)}
        self.assertEqual(earlier(r, idx, "d", 3, positions), ["c", "b"])

    def test_no_union_or_cross_source(self):
        links = {
            "a": [["u", 0, 1, 0, 1, ["ink"], False], ["u", 0, 1, 0, 1, ["pen"], False]],
            "b": [["v", 0, 1, 0, 1, ["ink", "pen"], True]],
        }
        idx = postings({}, links, {"a": "u", "b": "v"})
        rank = {"a": 1, "b": 2}
        fees = {"a": 10, "b": 8}
        results = orders(rank, fees, idx, {"ink", "pen"}, Counter())
        self.assertEqual(results["direct"], ["a", "b"])
        self.assertEqual(results["extended"], ["b", "a"])
        none = orders(rank, fees, idx, {"unrelated"}, Counter())
        self.assertTrue(all(v == none["size"] for v in none.values()))

    def test_offsets(self):
        q = "Compare café tables."
        answer = "Café tables vary in size."
        req = [("u", *p) for p in parts(q, True)]
        got = {"a": list(align(req, list(parts(answer, False)), False))}
        self.assertEqual(len(got["a"]), 1)
        docs = {"u": {"content": q}, "a": {"content": answer}}
        validate({"links": got}, got, {"a": "u"}, docs)
        check = evidence(words("size"), docs, "u", "a", {"u": req}, got)
        self.assertTrue(check["expanded"])
        self.assertFalse(check["direct"])
        got["a"][0][4] = len(answer) + 1
        with self.assertRaises(AssertionError):
            validate({"links": got}, got, {"a": "u"}, docs)


class ExtensionTests(unittest.TestCase):
    def test_polite_request(self):
        q = "Please repair the bicycle."
        self.assertEqual(list(parts(q, True, polite=False)), [])
        self.assertEqual(len(list(parts(q, True))), 1)
        self.assertFalse(list(parts("Pleasant weather today.", True)))
        self.assertFalse(list(parts("I was pleased to see the bicycle.", True)))
        self.assertTrue(list(parts("Please, coordinate the delivery.", True)))

    def test_full_passage_only(self):
        text = "Tile cost. Painting cost."
        links = {"a": [], "b": [["u", 0, 4, 0, 10, ["tile"], False]]}
        idx = postings({}, links, {"a": "x", "b": "u"}, {"a": "", "b": text})
        vote = orders(
            {"a": 1, "b": 2},
            {"a": 1, "b": 1},
            idx,
            words("cost"),
            Counter(),
            expanded=True,
        )
        self.assertEqual(vote["extended"], ["a", "b"])
        self.assertEqual(vote["passage"], ["b", "a"])
        other = orders(
            {"a": 1, "b": 2},
            {"a": 1, "b": 1},
            idx,
            words("painting"),
            Counter(),
            expanded=True,
        )
        self.assertEqual(other["passage"], ["a", "b"])


class BoundsTest(unittest.TestCase):
    def test_oracle_differs_from_union(self):
        from bounds import classify

        rows = {"wide": {"u", "a"}, "other": {"u", "b"}}
        self.assertEqual(classify({"u", "b"}, rows, {"a", "b"})["oracle"], 1)
        c = classify({"a", "b"}, rows, {"a", "b"})
        self.assertEqual((c["oracle"], c["union"]), (0, 1))
        c = classify({"w", "z"}, rows, {"z"})
        self.assertEqual(
            (c["union"], c["unseen_user_sets"], c["unseen_both_sets"]), (0, 1, 1)
        )


class FollowTests(unittest.TestCase):
    def test_unique_and_full(self):
        from extra_read import follow

        result = follow(
            {"a"},
            [{"b", "c"}, {"c"}],
            {"a": 1, "b": 2, "c": 3, "d": 4},
            {"a": 1, "b": 2, "c": 2, "d": 5},
            3,
        )
        self.assertEqual(result, {"ordinary": ["b"], "votes": ["c"]})

    def test_match_spent(self):
        from extra_read import compare

        menus = {
            arm: {"large"}
            for arm in ("size", "parent", "direct", "extended", "passage")
        }
        d = compare(set(), menus, {"small": 1, "large": 2}, {"small": 3, "large": 5}, 6)
        self.assertEqual(d["ordinary"], ["small"])
        self.assertEqual(d["votes"], ["large"])
        self.assertEqual(d["matched"], ["small"])
