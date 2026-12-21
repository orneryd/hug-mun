import itertools
import unittest

from grade_claims import bounds, spill
from group_reports import groupkeys
from pack_source import sizes, stats, unpack
from select_claims import delay, keys, warnings


class Distinct(unittest.TestCase):
    def test_bounds(self):
        ids = [[1, 2], [3], [4, 5]]
        resolutions = list(itertools.product(*ids))
        for mask in range(32):
            page = {i + 1 for i in range(5) if mask & (1 << i)}
            options = [set(r) <= page for r in resolutions]
            self.assertEqual(bounds(ids, page), (all(options), any(options)))

    def test_delayed_retained(self):
        sig = [{str(i)} for i in range(27)]
        sig[24] = {"0", "1"}
        sig[25] = {"1", "novel"}
        sig[26] = set()
        result, repeats = delay(list(range(27)), sig)
        self.assertEqual(repeats, [24])
        self.assertEqual(result, [*range(24), 25, 26, 24])
        self.assertEqual(sorted(result), list(range(27)))

    def test_clues(self):
        statements = [
            "Alex rode bike",
            "Alex rode bike?",
            "Alex rode bike 10",
            "Alex rode bike 11",
            "Alex rode bike before",
            "Alex rode bike after",
            "Alex rode bike never",
        ]
        shaped = set()
        for line in statements:
            f = [[0, len(line), 5, 9, "ride", [0, 4], [10, 14], []]]
            _, s, _, _ = keys(line, [[0, len(line), [5]]], f)
            shaped.update(s)
        self.assertEqual(len(shaped), len(statements))

    def test_warnings(self):
        flags = warnings({"bag", "sage", "5"}, {"5"}, [{"sage"}, {"bag"}])
        self.assertTrue(flags["no_pair"] and flags["specific"] and flags["missing"])
        self.assertFalse(flags["no_match"])
        self.assertFalse(warnings({"bag"}, set(), [{"bag"}])["no_pair"])

    def test_extension(self):
        a = spill(list(range(140)), list(reversed(range(140))))
        self.assertEqual(a[:96], list(range(96)))
        self.assertEqual(a[96:], list(range(139, 115, -1)))

    def test_refs(self):
        # Identical user assertions, separate provenance, mutually exclusive replies.
        source = 'Élodie said "some \\ items 🧤 are missing".\n' * 4
        first = [["u1", "user", "May", source], ["a2", "assistant", None, "Blue."]]
        second = [["u3", "user", "June", source], ["a4", "assistant", None, "Green."]]
        matrix = sizes([first, second], 5000)
        full = stats(matrix, 5000)
        self.assertGreater(full["refs"], 0)
        small = stats(matrix, full["packed_cost"])
        self.assertEqual((small["plain"], small["packed"]), (1, 2))
        self.assertEqual(stats(matrix, 0)["packed"], 0)
        self.assertEqual(sizes([second], 5000)[0][2], 0)

    def test_bad_reference(self):
        for ref in [[-1, 0, 1], [1, 0, 1], [0, -1, 1], [0, 0, 0], [0, 1, 2]]:
            with self.assertRaises(ValueError):
                unpack([ref], ["ok"])
        self.assertEqual(unpack([[0, 0, 2], "!"], ["ok"]), "ok!")

    def test_origin(self):
        record = {"id": "r07", "text": "As r02 reported."}
        self.assertEqual(groupkeys(record, "?????", {"r07"})["cited"], "r07")
        self.assertEqual(groupkeys(record, "?????", {"r07", "r02"})["cited"], "r02")
        record["text"] += " r04 said so too."
        keys = groupkeys(record, "?????", {"r07", "r02", "r04"})
        self.assertEqual(keys["cited"], "r07")
        self.assertEqual(keys["identifier"], "r07")
