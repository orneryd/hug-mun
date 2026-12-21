import unittest
from compare import lookup, metrics
from inspect_copy import strip_label


class Study(unittest.TestCase):
    def test_label(self):
        for s in ("**Axle: new [X9]**", "axle: new [X9]", "new [X9]"):
            self.assertEqual(strip_label(s, "axle"), "new [X9]")
        for s in (
            "Truck: new [X9]",
            "Axle: new [X8]",
            "Axle: new [X9]\nother [T8]",
            "not new [X9]",
        ):
            self.assertNotEqual(strip_label(s, "axle"), "new [X9]")

    def test_abstain(self):
        rows = ["axle: new [X9]", "truck: lost [T8]"]
        self.assertEqual(lookup("show AXLE", rows), "new [X9]")
        for q in ["axles", "axle or truck", "car"]:
            self.assertIsNone(lookup(q, rows))
        self.assertIsNone(lookup("axle", rows + ["axle: lost [T8]"]))

    def test_both_orders(self):
        def item(a, b, text):
            return dict(scores=[a, b], copy=dict(tokens=[1, 2], decode=100, text=text))

        keys = [dict(lines=["axle: new [X9]", "truck: lost [T8]"])]
        left = item(2, 1, "new [X9]")
        for right in (item(2, 1, "lost [X9]"), item(1, 1, "new [T8]")):
            out = metrics(keys, [[left, right]])
            self.assertEqual(
                [out[k] for k in ("select", "copy", "mixed", "copy_single")],
                [0, 0, 1, 1],
            )
        out = metrics(keys, [[left, item(1, 2, "new [X9]")]])
        self.assertEqual(
            [out[k] for k in ("select", "copy", "mixed", "copy_single")], [1, 1, 0, 2]
        )


class ContractTests(unittest.TestCase):
    def test_decisions(self):
        from contract import decide
        from exercise import fixtures
        from deliver import deliver

        rows, cases = fixtures()
        actions = {
            "supported": "answer",
            "contradiction": "clarify_conflict",
            "unknown": "clarify_missing",
            "paradox": "clarify_order",
        }
        for req, status, basis, values in cases:
            with self.subTest(request=req):
                result = decide(rows, **req)
                self.assertEqual(
                    (result["status"], result["basis"], result["values"]),
                    (status, basis, values),
                )
                for proposal in [*actions.values(), None, "invent"]:
                    delivered = deliver(result, proposal, rows)
                    self.assertEqual(delivered["action"], actions[status])
                    self.assertEqual(delivered["evidence"], result["evidence"])
                    self.assertEqual(delivered["values"], values)
                    self.assertEqual(
                        delivered["overridden"], proposal != actions[status]
                    )
                if result["evidence"]:
                    with self.assertRaises(ValueError):
                        deliver(result, "answer", [])

    def test_keep_unaffected_relation_and_reread(self):
        from contract import decide
        from exercise import claim
        from deliver import deliver

        req = dict(
            scope="case",
            subject="e1",
            predicate="condition",
            rule="one",
            at=3,
            known=10,
            complete=True,
        )
        first = claim("a", "ready", predicate="condition", scope="case")
        other = claim("b", "held", predicate="condition", scope="case")
        place = claim("c", "dock", predicate="location", scope="case")
        rows = [first, other, place]
        before = decide([first], **req)
        with self.assertRaises(ValueError):
            deliver(before, "answer", rows)
        result = deliver(decide(rows, **req), "answer", rows)
        self.assertEqual(result["action"], "clarify_conflict")
        self.assertEqual(result["basis"], ["a", "b"])
        self.assertEqual(result["values"], [])
        req["predicate"] = "location"
        resolved = deliver(decide(rows, **req), "answer", rows)
        self.assertEqual(resolved["values"], ["dock"])
        self.assertEqual(resolved["basis"], ["c"])
        req["complete"] = None
        self.assertEqual(decide(rows, **req)["status"], "unknown")
        del req["complete"]
        with self.assertRaises(TypeError):
            decide(rows, **req)

    def test_changed_source_after_decision(self):
        from contract import decide
        from exercise import fixtures
        from deliver import deliver

        rows, cases = fixtures()
        req = next(req for req, status, _, _ in cases if status == "supported")
        before = decide(rows, **req)
        source = next(r for r in rows if r in before["evidence"])
        source["address"] = "changed"
        with self.assertRaisesRegex(ValueError, "reread"):
            deliver(before, "answer", rows)

    def test_opaque_ids(self):
        from exercise import fixtures
        from contract import decide

        rows, cases = fixtures()
        for req, status, basis, values in cases:
            request = dict(req, scope="s42", predicate="rel17")
            mapped = [
                dict(r, scope="s42", predicate="rel17")
                for r in rows
                if r["scope"] == req["scope"]
            ]
            d = decide(mapped, **request)
            self.assertEqual(
                (d["status"], d["basis"], d["values"]), (status, basis, values)
            )


if __name__ == "__main__":
    unittest.main()
