"""Checks for report boundaries, temporal direction, allocation and retrieval."""

from unittest import TestCase

from action_bank import mentions
from reading import print_page

from bridge import Index, retrieve
from deliver import allocate


class TestBridge(TestCase):
    def setUp(self):
        self.bank = {}
        for i, reports in enumerate(
            [
                ["Booked 🚲 repair.", "Long irrelevant chatter in the waiting room"],
                ["Bike ready"],
                ["Wheel repaired"],
                ["Later"],
                ["X" * 481],
            ],
            1,
        ):
            self.bank[f"u{i}"] = [[0, len(t), t, None, False, []] for t in reports]
        self.obs = {k: [[] for _ in rows] for k, rows in self.bank.items()}
        self.cues = {k: [mentions(s[2]) for s in rows] for k, rows in self.bank.items()}
        self.index = Index(self.bank, self.cues)
        self.rows = [["u1", j, 0, len(s[2])] for j, s in enumerate(self.bank["u1"])]
        self.rec = {"pairs": [[["u1", 0], ["u3", 0]]], "joint": [0], "flat": [0]}
        self.size = len(print_page(self.bank, self.rows, "lines", 32000)[0])

    def test_full_anchor_only(self):
        sim = dict.fromkeys(self.bank, 0)
        self.assertEqual(
            self.index.select("repair", [["u1", 0, 0, 3]], sim), ([], [], 0)
        )
        one, many, _ = self.index.select("repair", self.rows, sim)
        for pairs in (one, many):
            self.assertEqual({a[0] for a, b in pairs}, {"u1"})
            self.assertEqual({b[0] for a, b in pairs}, {"u2", "u3", "u4"})
            self.assertEqual(len(pairs), 3)

    def test_exclude_unseen_sensitive_terms_from_queries(self):
        self.cues["u2"][0] = [[0, 4, "restricted", "noun", ["restricted"]]]
        _, _, channels = self.index.queries(
            "wheel", self.rows, dict.fromkeys(self.bank, 0)
        )
        self.assertTrue(channels)
        self.assertTrue(all("restricted" not in focus for _, focus, _ in channels))

    def test_credit_and_protection(self):
        def take(method):
            return allocate(
                self.bank, self.obs, self.rows, "repair", self.rec, method, self.size
            )

        self.assertEqual(take("spare")[0]["rows"], self.rows)
        page, stats = take("Pair")
        self.assertEqual([r[0] for r in page["rows"]], ["u1", "u3"])
        self.assertEqual(stats["freed"], len(self.bank["u1"][1][2]) + 1)
        self.bank["u1"][1][4] = True
        self.assertEqual(take("Pair")[0]["rows"], self.rows)
        self.bank["u1"][1][4] = False
        self.obs["u1"][1] = [1]
        self.assertEqual(take("Pair")[0]["rows"], self.rows)

    def test_insufficient_credit_never_removes(self):
        self.bank["u3"][0][1:3] = [200, "x" * 200]
        page, stats = allocate(
            self.bank, self.obs, self.rows, "repair", self.rec, "Pair", self.size
        )
        self.assertEqual((page["rows"], stats["freed"]), (self.rows, 0))

    def test_final_whole_statement(self):
        rows = [self.rows[0], ["u2", 0, 0, 10]]
        size = len(print_page(self.bank, rows, "lines", 32000)[0])
        rec = {"pairs": [[["u1", 0], ["u4", 0]]], "joint": [0], "flat": [0]}
        for m, n in (("Pair", 0), ("exchange", 1)):
            page, stats = allocate(self.bank, self.obs, rows, "repair", rec, m, size)
            self.assertEqual(stats["lost"], n)
            self.assertEqual(page["rows"][0], rows[0])

    def test_time_order_and_missing_proof(self):
        pairs = [(("u3", 0), ("u2", 0)), (("u3", 0), ("u4", 0))]

        def probe(req):
            self.assertEqual(req["Links"], [["a2", "a1"], ["a3", "a2"]])
            return {
                "Live": req["Links"],
                "Flat": ["a2", "a1", "a3"],
                "Joint": ["a3", "a2", "a1"],
                "Checked": 1,
            }

        args = (self.index, self.obs, pairs, "bike", [1], lambda k: [1])
        self.assertEqual(retrieve(probe, *args)["joint"], [1, 0])
        with self.assertRaises(AssertionError):
            retrieve(lambda req: {**probe(req), "Live": []}, *args)

    def test_empty_path_abstains(self):
        self.rec["joint"] = []
        self.assertEqual(
            allocate(self.bank, self.obs, self.rows, "repair", self.rec, "Pair")[0][
                "rows"
            ],
            self.rows,
        )
        self.assertEqual(
            allocate(self.bank, self.obs, self.rows, "repair", self.rec, "flat")[1][
                "used"
            ],
            1,
        )


class TestAgreement(TestCase):
    def test_reports_can_share_an_unnamed_vehicle(self):
        from histories import possibilities, reorder

        ids = {0: "a", 1: "b", 2: "c", 3: "d"}
        paths = [{0: (v,), 1: (v,), 2: (1,), 3: (3,)} for v in (1, 2)]
        n, possible, links = possibilities(paths, ids)
        self.assertEqual(n, 2)
        self.assertEqual(possible["a"], {1, 2})
        self.assertEqual(reorder("a", ["d", "c", "b"], links), (["b"], ["b", "c"]))
        self.assertEqual(reorder("a", ["d", "c", "b"], {}), ([], []))
        paths.append({0: (1,), 1: (2,), 2: (1,), 3: (3,)})
        _, _, links = possibilities(paths, ids)
        self.assertEqual(reorder("a", ["b"], links), ([], ["b"]))

    def test_duplicate_keeps_own_position_and_new_material_stays_literal(self):
        from repeat import decode, encode, unpack

        text = "Hello,\nthere 🚲"
        bank = {f"u{i}": [[0, len(text), text]] for i in range(1, 4)}
        rows = [[k, 0, 0, len(text)] for k in bank]
        body, refs = encode(bank, rows, {"u2"})
        self.assertEqual(refs, [3])
        self.assertEqual(list(decode(body)), [text] * 3)
        size, addresses, _ = unpack(
            bank, {"mode": "repeat", "new": ["u2"], "rows": rows}
        )
        self.assertEqual(size, len(body))
        self.assertEqual([a[0] for a in addresses], [1, 2, 3])

    def test_reference_must_be_direct_and_backward(self):
        from repeat import PREFIX, decode

        for line in ("↩0001", "↩0000", "copy\n↩0001\n↩0002", "↩01", "↩-001"):
            with self.assertRaises(AssertionError):
                list(decode(PREFIX + line + "\n"))
