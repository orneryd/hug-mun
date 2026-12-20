"""Test selection independently of benchmark reference values."""

import unittest
from itertools import product

from stage_owner import anchor, choose, query, read, verify


class StageOwnerTests(unittest.TestCase):
    def test_possession(self):
        registry = {"mara": 1, "jo": 2}
        for text, speaker, owner in [
            ("My bike was repaired on Tuesday", "mara", 1),
            ("Jo’s bike was repaired on Tuesday", "mara", 2),
            ("Her bike was repaired on Tuesday", "mara", 0),
            ("My bike was repaired on Tuesday", "", 0),
        ]:
            self.assertEqual(read(text, speaker, registry, 1)["owner"], owner)
        self.assertEqual(
            anchor(
                ["My", "bike", "Jo", "s", "car"], {"theme": [2], "person": [5]}, "mara"
            ),
            "",
        )

    def test_unknown(self):
        a = {"uid": 1, "owner": 1, "roles": [1], "uncertain": False}
        b = {"uid": 2, "owner": 0, "roles": [], "uncertain": True}
        self.assertEqual(choose(query(1, 1, [a, b], "both")), [[1, 2], 0])
        self.assertEqual(choose(query(1, 1, [a, b], "owner")), [[1], 1])
        self.assertEqual(choose(query(1, 1, [a | {"owner": 0}], "both")), [[1], 0])
        self.assertEqual(choose(query(1, 1, [a | {"roles": [1, 1]}], "both")), [[1], 0])

    def test_role_and_order(self):
        rows = []
        for owner, other, role, arm in product(
            range(3), range(3), range(1, 6), ("stage", "owner", "both")
        ):
            a = {"uid": 1, "owner": 1, "roles": [1], "uncertain": False}
            b = {"uid": 2, "owner": other, "roles": [role], "uncertain": False}
            for order in ([a, b], [b, a]):
                q = query(1, owner, order, arm)
                rows.append(q)
                expected = (arm == "stage" or owner in (0, 1)) and (
                    role != 1 or (arm != "stage" and owner == 1 and other == 2)
                )
                second = arm != "stage" and owner == other == 2 and role == 1
                self.assertEqual(choose(q)[1], 2 if second else int(expected))
        verify(rows)
