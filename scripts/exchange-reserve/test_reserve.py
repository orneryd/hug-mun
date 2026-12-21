import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from selection import candidate_order, reserve, verified


class TestReserve(TestCase):
    def take(self, cap, seen=(), arm="exchange"):
        return reserve(
            ["a", "b"],
            arm,
            cap,
            set(seen),
            {"a": "x", "b": "y"},
            {"x": ("x", "z")},
            {"x": 1, "a": 2, "z": 3, "y": 2, "b": 2},
        )

    def test_exact_charge_includes_dispute(self):
        self.assertEqual(self.take(6), (["a"], {"a", "x", "z"}, 6))
        self.assertEqual(self.take(5), (["b"], {"b", "y"}, 4))
        self.assertEqual(self.take(3), ([], set(), 0))

    def test_no_double_charge(self):
        self.assertEqual(self.take(2, ["x", "z"]), (["a"], {"a"}, 2))
        self.assertEqual(self.take(3, ["x", "z", "a"]), ([], set(), 0))
        self.assertEqual(self.take(10, [], "visible"), ([], set(), 0))

    def test_vote_and_scope(self):
        walk = {"direct": ["a"], "pool": ["a", "b"], "guided": ["b"]}
        args = (["x", "y"], walk, {"a": "x", "b": "y"})
        self.assertEqual(candidate_order(*args, True), ["b", "a"])
        self.assertEqual(candidate_order(*args, False), ["a", "b"])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "streams").mkdir()
            p = root / "streams" / "h.json"
            entry = {"role": "reply", "form": json.dumps(["x", "a"]), "ids": ["x", "a"]}
            p.write_text(json.dumps([entry]))
            self.assertEqual(
                verified(root, p.name, {"pairs": [["x", "a"]]}), [["x", "a"]]
            )
            for wrong in (
                [],
                [dict(entry, ids=["x"])],
                [dict(entry, role="citation")],
                [entry, entry],
            ):
                p.write_text(json.dumps(wrong))
                with self.assertRaises(ValueError):
                    verified(root, p.name, {"pairs": [["x", "a"]]})
