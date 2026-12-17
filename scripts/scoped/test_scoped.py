import unittest

from analyze import select
from pools import interleave, pools
from prepare import prepare


def hits():
    return [[[0, 1], [0, 2], [3]]] + [[[i], [i], []] for i in range(10)]


class SectionTest(unittest.TestCase):
    def test_rank_first_and_rotation(self):
        self.assertEqual(interleave([[0, 1], [0, 2], [3]]), [0, 3, 1, 2])
        full, matched = pools(hits(), [1]*10, 19)
        self.assertEqual(full[1], [9] + list(range(9)))
        self.assertEqual(matched, ([0, 3, 1, 2], [9, 0, 1, 2]))
        raw = hits()
        raw[0] = [[], [], []]
        self.assertEqual(pools(raw, [1]*10, 0)[1], ([], []))

    def test_bad_scope(self):
        for bad in [[1], [0, 0], [-1]]:
            raw = hits()
            raw[1][0] = bad
            with self.assertRaises(ValueError):
                pools(raw, [1]*10, 0)
        with self.assertRaises(ValueError):
            pools(hits(), [1]*9, 0)

    def test_equal_candidates_charged_separately_from_packing(self):
        record = dict(raw=hits(), ns=[20]+[5]*10, order=[9, 2, 3, 0, 1], cached=4)
        original = dict(lengths=[1]*10, ranked=[0, 1, 2, 3], costs=[10000]*10)
        stats, plans = select(record, original, 9)
        self.assertEqual(stats["sections_ns"], 50)
        self.assertEqual(stats["global_ns"], 20)
        self.assertEqual(stats["shared"], 3)
        self.assertEqual(plans[0]["matched"], [2, 3, 0, 1])
        self.assertEqual(plans[1]["matched"], [9, 2, 0, 1])
        self.assertEqual(plans[1]["ranked_only"], [2, 9])
        self.assertEqual(plans[0]["early_rounds"], [0, 2])
        self.assertEqual(plans[1]["early_rounds"], [0, 9])
        with self.assertRaises(AssertionError):
            select(dict(record, order=[9, 2, 0, 1]), original, 9)

    def test_paired_requests(self):
        data = dict(items=[dict(id=i, scope="T") for i in range(10)],
                    queries=[dict(scope="T", text="a"), dict(scope="T", text="b")])
        result = prepare(data, {"T": [[i] for i in range(10)]}, [1, 0])
        queries = result["queries"]
        self.assertEqual([q["depth"] for q in queries], [40]+[4]*20+[40])
        self.assertEqual([q["text"] for q in queries], ["b"]*11+["a"]*11)
        for i, item in enumerate(result["items"]):
            self.assertEqual(item["section"], queries[i+1]["section"])
            self.assertEqual(item["section"], queries[i+11]["section"])

    def test_overlapping_groups_count_once(self):
        from overlap import overlap
        groups = [{1, 2}, {3}, {4}, {5}]
        result = overlap({1, 3}, {2, 4}, groups)
        self.assertEqual(result, dict(both=1, global_only=1, sections_only=1,
                                      neither=1, uncapped_complete=0))
        self.assertEqual(overlap({1, 3}, {2, 4}, groups[:-1])["uncapped_complete"], 1)
