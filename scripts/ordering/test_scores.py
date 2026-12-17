import unittest
from score import paired, score


class TestScoring(unittest.TestCase):
    def test_group_alternatives_and_missing_sources(self):
        self.assertEqual(score([[[1], [3]], [[3]]], {3}), (2, 1, 0))
        self.assertEqual(score([[[1], [3]], [[3]]], {1, 3}), (2, 1, 1))
        self.assertEqual(score([[[]]], set()), (0, 0, 0))
        self.assertEqual(score([[[]]], set(), False), (0, 0, 0))

    def test_repeated_source_numbers(self):
        refs = [[[0, 10]], [[1]]]
        self.assertEqual(score(refs, {0, 1}), (1, 0, 0))
        self.assertEqual(score(refs, {0, 1}, False), (2, 1, 1))
        self.assertEqual(score(refs, {0, 1, 10}), (2, 1, 1))

    def test_bootstrap_unit_is_thread(self):
        rows = [dict(thread=t, complete=q, baseline=1-q) for t in range(3) for q in (0,1)]
        self.assertEqual(paired(rows), [0,0,0,0,0,1])
        for r in rows:
            r.update(complete=1,baseline=0)
        self.assertEqual(paired(rows), [100,100,100,3,0,.25])
