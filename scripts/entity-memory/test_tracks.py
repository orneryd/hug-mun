import unittest

import numpy as np
from state import recurrent

from anchors import stream
from tracks import states


def hints(*texts):
    return stream([{"text": x, "id": str(i)} for i, x in enumerate(texts)], {})[0]


class Tests(unittest.TestCase):
    def test_distinct_and_switch(self):
        rows = hints("Atlas15", "Atlas21", "Atlas15", "Atlas15 and Atlas21")
        self.assertEqual([r["parents"] for r in rows], [[], [], [0], [2, 1]])
        self.assertIsNone(rows[-1]["strict"])

    def test_one_step(self):
        rows = hints("Atlas15", "It stopped.", "It works.", "Atlas15")
        self.assertIsNone(rows[1]["strict"])
        self.assertEqual(rows[1]["loose"], rows[0]["strict"])
        self.assertIsNone(rows[2]["loose"])
        self.assertEqual(rows[-1]["parents"], [0])

    def test_correction_and_return(self):
        records = ["Atlas15", "Atlas21", "Correction for Atlas15", "Atlas15", "Atlas21"]
        rows = hints(*records)
        self.assertEqual(hints(*records[:2]), rows[:2])
        self.assertIsNone(rows[2]["strict"])
        self.assertNotEqual(rows[3]["strict"], rows[0]["strict"])
        self.assertFalse(rows[3]["parents"])
        self.assertEqual(rows[4]["parents"], [1])

    def test_owners(self):
        parsed = {
            "Mara's bike": ["mara", "bike"],
            "Ada's bicycle": ["ada", "bicycle"],
            "Ada's bike": ["ada", "bike"],
        }
        rows, _ = stream(
            [{"id": str(i), "text": x} for i, x in enumerate(parsed)], parsed
        )
        self.assertEqual(rows[-1]["parents"], [1])
        self.assertNotEqual(rows[0]["strict"], rows[1]["strict"])

    def test_group_equivalence(self):
        x = np.array([[1, 0], [0, 1], [0.8, 0.6], [0, 1]], dtype=np.float32)
        h = states(x, ["A", "B", "A", None])
        np.testing.assert_allclose(h[[0, 2]], recurrent(x[[0, 2]], True))
        np.testing.assert_array_equal(h[[1, 3]], x[[1, 3]])
        np.testing.assert_array_equal(h[:2], states(x[:2], ["A", "B"]))

    def test_unbound_correction_does_not_identify_its_target(self):
        rows = hints("Atlas15", "Correction, it was a different one.", "Atlas15")
        self.assertIsNone(rows[1]["loose"])
        # Known weakness. The stale hint survives, never use it for admission.
        self.assertEqual(rows[2]["parents"], [0])

    def test_late_report_links_by_receipt(self):
        rows = hints("Atlas15 returned Friday", "Atlas15 broke earlier on Monday")
        self.assertEqual(rows[0]["parents"], [])
        self.assertEqual(rows[1]["parents"], [0])
