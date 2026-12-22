import unittest

from event_intervals import anchors, between, connect, decompose


class BridgeTests(unittest.TestCase):
    def test_all_endpoint_sets(self):
        ids = list(range(6))
        sets = [{k for k in ids if mask & (1 << k)} for mask in range(64)]
        for a in sets:
            for b in sets:
                want = {
                    i
                    for x in a
                    for y in b
                    if x != y
                    for i in range(min(x, y), max(x, y) + 1)
                }
                self.assertEqual(list(between(ids, a, b)), sorted(want))

    def test_no_cross_stream(self):
        self.assertEqual(connect(["abc", "cde"], {"a"}, {"e"}), (set(), 0))
        self.assertEqual(connect(["abc", "cde"], {"a", "e"}, {"c"}), (set("abcde"), 2))

    def test_guidance_requires_a_match(self):
        p = {"move": set("ab"), "bike": set("ac")}
        self.assertEqual(anchors(p, set(p), set("bd")), set("ab"))
        self.assertEqual(anchors(p, {"bike"}, set("d")), set("ac"))
        self.assertFalse(anchors(p, set(), set("d")))

    def test_question(self):
        self.assertEqual(
            decompose("Between moving and fixing the bicycle?"),
            ("explicit", {"moving"}, {"fixing", "bicycle"}),
        )
        self.assertEqual(decompose("After moving, I fixed the bicycle.")[0], "explicit")
        self.assertEqual(
            decompose("In what order did I discuss my bicycle?")[0], "topic"
        )
        self.assertEqual(decompose("What happened after that?")[0], "unbound")
        self.assertEqual(decompose("Where is the bicycle?")[0], "other")

    def test_no_self_confirmation(self):
        self.assertFalse(between("abc", {"a"}, {"a"}))
        self.assertEqual(between("abc", {"a", "c"}, {"a", "c"}), "abc")
