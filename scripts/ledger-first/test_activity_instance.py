import unittest
from collections import Counter

from activity_instance import admit, allow, evidence, mask, options, rank


class InstanceTests(unittest.TestCase):
    def test_key(self):
        same = ("Project Alpha started", "Project Alpha finished")
        mixed = (same[0], "Project Beta finished")
        self.assertEqual(evidence(same, ("", "")), "shared")
        self.assertEqual(evidence(mixed, ("", "")), "conflict")
        self.assertEqual(evidence(mixed, mixed), "distinct")
        self.assertEqual(evidence(mixed, mixed[::-1]), "conflict")
        self.assertEqual(evidence(("order #714", "Order 714"), ("", "")), "shared")
        self.assertEqual(evidence(("Project A", "Project B"), ("", "")), "conflict")

    def test_uncertain(self):
        for text in (
            "correction to Project A",
            "Project A or Project B",
            "not Project A",
        ):
            self.assertEqual(evidence((text, "Project A"), ("", "")), "uncertain")
        self.assertEqual(evidence(("my trip", "my trip"), ("", "")), "unknown")
        self.assertEqual(evidence(("Project A", "trip A"), ("", "")), "unknown")
        self.assertNotIn("2024", mask("Bike fixed March 12, 2024"))

    def test_policy(self):
        self.assertFalse(allow(True, False, False, True, True, False))
        self.assertFalse(allow(False, True, False, True, True, False))
        self.assertTrue(allow(False, False, True, False, False, False))
        self.assertFalse(allow(False, False, True, True, True, True))
        self.assertFalse(admit(True, False, True, True, False))
        self.assertFalse(admit(False, True, True, True, True))
        self.assertFalse(admit(True, True, True, False, False))
        self.assertTrue(admit(True, True, True, True, True))

    def test_repeat(self):
        bank = [
            {
                "turn": i,
                "text": f"Project {name} repair {action} on March {i}, 2024.",
                "dates": [[2024, 3, i]],
                "role": "O",
                "blocked": False,
            }
            for i, (name, action) in enumerate(
                [
                    ("Alpha", "started"),
                    ("Beta", "finished"),
                    ("Alpha", "finished"),
                    ("Alpha", "finished"),
                ],
                1,
            )
        ]
        pool = dict(
            options(
                "x",
                bank,
                ["repair start", "repair finish"],
                [[0], [0, 1, 2, 3]],
                {},
                [Counter(), Counter()],
            )
        )
        self.assertEqual(len(pool), 3)
        self.assertTrue(set(rank(pool, [])).isdisjoint(next(iter(pool.values()))))
        self.assertEqual(pool[((1, 1), (2, 1))]["allowed"], 0)
        # Two finishes under one key are separate hypotheses.
        self.assertEqual(rank(pool, [])["strict"], [((1, 1), (3, 1)), ((1, 1), (4, 1))])
        self.assertEqual(rank(pool, [])["prior"], [])

    def test_explicit_comparison(self):
        self.assertEqual(
            evidence(("trip A", "trip B"), ("trip A", "trip B")), "distinct"
        )
        self.assertEqual(
            evidence(("flight AB123", "flight AB124"), ("", "")), "conflict"
        )
        self.assertEqual(rank({}, [])["retain"], [])

    def test_delayed(self):
        from activity_instance_alternatives import select

        x, y, z = (1, 1), (1, 2), (2, 1)
        self.assertEqual(
            select({x: 2}, {x: 3, y: 2, z: 1}, [(x, z)], {(x, z)}),
            ([(x, z)], [(x, y), (x, z)], [(x, z), (x, y)]),
        )
        self.assertEqual(select({x: 2}, {x: 3}, [], set()), ([], [], []))
