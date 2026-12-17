import unittest

from prepare import check
from experiment import pools, select


class SourceChecks(unittest.TestCase):
    def test_source_links(self):
        doc = "Sam left."
        r = dict(text="Sam left", spans=[[0, 3, "subject"], [4, 8, "action"]], sentences=[[0, 9]])
        self.assertEqual(check(doc, r), {"subject", "action"})
        self.assertEqual(check(doc, dict(text=doc, spans=[], sentences=[])), set())
        for invalid in (dict(r, text="Kim left"), dict(r, sentences=[]), dict(r, spans=r["spans"][::-1]),
                        dict(r, sentences=[[0, 10]]), dict(r, spans=[[0, 3, "mystery"]]),
                        dict(r, spans=[]), dict(r, sentences=[[4, 8]])):
            with self.assertRaises(ValueError):
                check(doc, invalid)

    def test_channels_and_packing(self):
        common = {"raw": [[[0, 2], [], [1]]]}
        record = {"keyword": [[0, 3], [4, 5]], "order": [4, 5, 0, 3, 2, 1]}
        union, matched = pools(common, record, 6)
        self.assertEqual(union, [[0, 1, 2, 3], [0, 4, 1, 2, 5]])
        self.assertEqual(matched, [[0, 1, 2, 3], [0, 4, 1, 2]])
        args = dict(lengths=[3, 3], costs=[9999, 5000, 4000, 9000, 15000, 8000])
        with self.assertRaises(AssertionError):
            select(common, record, args)
        record["order"].remove(5)
        plans = select(common, record, args)
        self.assertEqual(plans["event"]["ranked_only"], [2, 4])
        self.assertEqual(plans["full"]["ranked_only"], [0, 3])
        for bad in ([-1], [6], [0, 0]):
            with self.assertRaises(ValueError):
                pools(common, dict(keyword=[bad, []]), 6)

    def test_mixed_reference_modes_write_same_columns(self):
        from experiment import trial
        first, *rest = trial("1M")[0]
        self.assertTrue(any(r["mode"] == "unique" for r in rest))
        self.assertTrue(all(r.keys() == first.keys() for r in rest))
