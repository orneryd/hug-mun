import unittest

from contract_panel import observation
from read_projection import read, request


class ProjectionTests(unittest.TestCase):
    def test_missing_receipt_cannot_be_invented(self):
        row = observation("k", "north", "Moved north.", recorded=None)
        with self.assertRaisesRegex(ValueError, "recorded coordinate"):
            read([row], request(row, 10, 5, complete=True))

    def test_complete_does_not_supply_identity_or_date(self):
        row = observation("k", "north", "Moved north.")
        for change in ({"subject": ""}, {"since": None}, {"mode": "possible"}):
            candidate = dict(row, **change)
            ans = read([candidate], request(candidate, 10, 5, complete=True))
            self.assertEqual(ans["status"], "unknown")
            self.assertEqual(ans["values"], [])
            self.assertEqual(ans["evidence"], [candidate])

    def test_scope_and_cut(self):
        row = observation("a", "north", "Moved north.")
        rhs = [
            dict(row, scope="elsewhere", object="east"),
            dict(row, id="b", recorded=11, object="west"),
        ]
        ans = read([row, *rhs], request(row, 10, 5, complete=True))
        self.assertEqual(ans["status"], "supported")
        self.assertEqual(ans["evidence"], [row])
        self.assertEqual(ans["values"], ["north"])
