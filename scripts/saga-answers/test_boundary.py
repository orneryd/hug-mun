import hashlib
import io
import unittest
from collections import Counter

from contract_panel import scenarios

from decision import present
from handoff import digest, envelope, pack, resolve


class Contract(unittest.TestCase):
    def test_scoped(self):
        results = Counter()
        for name, rows, q, state, basis, values in scenarios():
            for order in (rows, rows[::-1]):
                d = present(order, q, checked_context=True)
                self.assertEqual(
                    (state, sorted(basis), values),
                    (d["status"], d["basis"], d["values"]),
                    name,
                )
                self.assertEqual(d["next"] == "return_field", state == "supported")
                self.assertEqual(
                    bool(d["question"]), state in {"contradiction", "paradox"}
                )
                if state in {"contradiction", "paradox"}:
                    self.assertEqual(present(order, q)["next"], "review_original")
            results[state] += 1
        self.assertEqual(sum(results.values()), 18)
        print(results)

    def test_source_problem_vs_open_reference(self):
        cases = {r[0]: r[1:3] for r in scenarios()}
        for name in ("missing page", "lost predecessor"):
            self.assertEqual(
                present(*cases[name], checked_context=True)["next"], "recover_scope"
            )
        a, q = cases["simple"]
        rows = [
            *a,
            dict(
                a[0],
                address="line/p",
                id="p",
                quote="The other box was in the north bay.",
            ),
        ]
        for checked, action in [
            (False, "review_original"),
            (True, "clarify_reference"),
        ]:
            d = present(rows, q, open_bindings=["a", "p"], checked_context=checked)
            self.assertEqual(d["next"], action)
            self.assertEqual(d["values"], [])
            self.assertEqual(d["basis"], ["a", "p"])
            self.assertEqual(
                [r["quote"] for r in d["evidence"]], [r["quote"] for r in rows]
            )
        with self.assertRaises(ValueError):
            present(rows, q, open_bindings=["invisible"])

    def test_source(self):
        text = "She planned a visit."
        note = {"unit_sha256": digest(text), "span": [0, len(text)], "reason": "open"}
        frame = [0, len(text), 4, 11, "plan", [], [14, 19], ["modal_cue"]]
        row = envelope("c", text, [frame], [note], ["d"])
        self.assertEqual(row["occurrence"], "unverified")
        self.assertEqual(row["paradox"], "unassessed")
        self.assertIn("possible_dispute", row["review_reasons"])
        with self.assertRaises(ValueError):
            envelope("c", "He planned a visit.", [frame], [note], [])
        data = pack(row)
        index = {"c": [0, len(data), hashlib.sha256(data).hexdigest()]}
        self.assertEqual(resolve(io.BytesIO(data), index, "c"), row)
        with self.assertRaises(ValueError):
            resolve(io.BytesIO(data[:-1]), index, "c")


if __name__ == "__main__":
    unittest.main()
