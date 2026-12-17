import unittest

from questions import expand, filtered, strip_format
from annotations import describe
from evaluate import prepare_choices, trace
from freeze_query import masks, pool_lists
import base64


class QueryTests(unittest.TestCase):
    def test_filter_boundaries(self):
        sentence = "On May 5, AI shipped XY 17."
        stop = {"on", "may"}
        self.assertEqual(filtered(sentence, stop), "shipped")
        self.assertEqual(filtered(sentence, stop, short=True), "5 ai shipped xy 17")
        self.assertEqual(filtered(sentence, stop, restore=True), "may shipped")
        self.assertEqual(filtered(sentence, stop, True, True), "on may 5 ai shipped xy 17")

    def test_format_and_annotations(self):
        for suffix in (" (mention 7 items in order)?", " (7 items)?",
                       " Mention ONLY and ONLY seven items."):
            self.assertEqual(strip_format("Events on May 5"+suffix), ("Events on May 5", 7))
        self.assertEqual(strip_format("Did she buy 7 items?"), ("Did she buy 7 items?", None))
        q = dict(question="Order (mention 2 items)?", ordering_tested=["one", "two"],
                 total_mentions=2, rubric=["one", "two"], source_chat_ids=[1, [2,3], 4],
                 conversation_references=["a", "b"])
        self.assertEqual(describe(q), dict(requested=2, total_mentions=2, ordering=2, rubric=2,
                                           references=2, groups=3, shape="mixed"))

    def test_feedback_uses_five_only(self):
        docs = [{"one","two","stop","new"}, {"one","two","stop"}, set(), set(), set(), {"new"}]
        self.assertEqual(expand(docs, list(range(6)), {"stop"}), ["one","two"])
        for invalid in ([0, 0], [-1], [6]):
            with self.assertRaises(ValueError):
                expand(docs, invalid, set())

    def test_match_inputs(self):
        common = dict(raw=[[[0],[],[1]]])
        kws = [[2], [3], [4], [5], [6], [7], [8], [0]]
        feature = dict(costs=[10000]*9,lengths=[4,5])
        record = dict(keyword=kws,order=[8,7,6,5,4,3,2,1,0])
        plans = prepare_choices(common, record, feature)
        self.assertEqual(plans["base"]["matched"], [2,0])
        self.assertEqual(plans["focus_expand"]["matched"], [1,0])
        self.assertEqual(plans["expand"]["openings"], [0,8])
        for bad in (kws[:-1], [[9]]+kws[1:], [[3,3]]+kws[1:]):
            with self.assertRaises(ValueError):
                pool_lists(common, bad, 9)
        with self.assertRaises(ValueError):
            prepare_choices(common, dict(record, order=[0,1]), feature)

    def test_group_recovery(self):
        flags = base64.b64decode(masks([{"a"}, {"b","z"}, {"c"}, {"d"}],
                                       [["a"],["a","b"],["a","c"],["a","b","c","d"]], ["z"]))
        self.assertEqual(list(flags), [1,18,4,8])
        groups = [[[0]], [[1],[2]], [[3]]]
        plan = {s: [1] for s in ("keyword","union","matched","ranked_only","openings")}
        zero, shared = list(trace(groups, {3}, flags, {"all":plan}))
        self.assertEqual([zero[x] for x in ("groups","short","stop","any_restored","matched")],
                         [1,1,1,1,1])
        self.assertEqual([shared[x] for x in ("groups","matched")], [1,0])
