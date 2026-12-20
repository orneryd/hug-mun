import unittest

from operation_router_dense import restore_compact
from reopen_source import aligned, candidates, choose, packet
from reopen_source_police import envelope
from reopen_source_reader import pair, size
from reopen_source_score import choose_letters, evaluate


class TestReopening(unittest.TestCase):
    def test_bounds(self):
        self.assertTrue(aligned(5, 9, 6, 9, "🚲abc", "abc"))
        for a, b, text in ((4, 8, ""), (6, 10, "abc"), (6, 6, ""), (6, 9, "abd")):
            self.assertFalse(aligned(5, 9, a, b, "🚲abc", text))

    def test_pair(self):
        bank = {
            f"u{k}": [[3, 13, "green bike"], [13, 24, "red bicycle"]] for k in range(35)
        }
        ptr = {k: [(1, 0, 3), (0, 0, 5)] for k in bank}
        ranked = candidates(bank, ptr, "green", list(bank))
        fixed = choose(bank, ranked)
        self.assertEqual(len({x[0] for x in fixed}), 24)
        data = {x: bank[x[0]][x[1]][2] for x in fixed}
        out = packet(bank, ranked, fixed, "green", data)
        self.assertEqual(list(out["short24"]), list(out["full24"]))
        req, k = pair("green", bank, out)
        self.assertEqual(k, 24)
        self.assertGreater(size(req["full24"]), size(req["short24"]))
        self.assertIn("A green bike", req["full24"]["messages"][1]["content"])
        self.assertNotIn("bike", req["short24"]["messages"][1]["content"])
        self.assertEqual(len(restore_compact(bank, out["spread"])[1]), 35)
        with self.assertRaises(KeyError):
            packet(bank, ranked, fixed, "green", {})

    def test_order(self):
        content = {"u1": [(0, 10, "green bike")], "u2": [(0, 10, "blue truck")]}
        chosen = choose_letters({"letters": "BAB", "n": 2}, content)
        self.assertEqual(list(chosen), ["u2", "u1"])
        for abstention in ("?", "invalid"):
            self.assertFalse(choose_letters({"letters": abstention, "n": 2}, content))
        g = [[["u1"]], [["u2"]]]
        data = evaluate(g, ["green bike", "blue truck"], chosen)
        self.assertEqual((data["correct"], data["reversed"]), (0, 1))
        partial = evaluate(g, ["green bicycle", "blue truck"], chosen)
        self.assertEqual((partial["hit"], partial["supported"]), (2, 1))
        self.assertEqual(evaluate(g, ["green bike"], chosen)["eligible"], 0)

    def test_time(self):
        data = {
            "places": {"Elm": "E", "Oak": "O"},
            "anchors": [["v", "tag", "A", 0, 0], ["v", "tag", "B", 9, 12]],
        }
        roads = {("E", "A"): 3, ("E", "B"): 2}
        text = "Earlier tonight at Elm."
        self.assertEqual(envelope(text, 10, "arrival", data, roads), (3, 10))
        self.assertEqual(envelope(text, 10, "final", data, roads), (3, 7))
        self.assertIsNone(envelope(text + " Oak", 10, "final", data, roads))
        self.assertIsNone(envelope("Elm", 10, "final", data, roads))
        self.assertIsNone(envelope(text, 2, "arrival", data, roads))
        self.assertEqual(envelope(text, 10, "arrival", data, None), (0, 10))


class TestAllocation(unittest.TestCase):
    def test_preserve_sources(self):
        from reopen_source_allocate import allocate, waterfill

        self.assertEqual(
            waterfill({"a": 10, "b": 2}, {"a": 1, "b": 2}, 9), {"a": 7, "b": 2}
        )
        keys = ["u3", "u14", "u9", "u2"]
        bank = {k: [[0, 6100, "g" * 6100]] for k in keys}
        bank["u3"] = [[0, 8000, "hat " * 2000], [8000, 16000, "red " * 2000]]
        text = {k: {"red"} if k == "u2" else set() for k in keys}
        out, size = allocate(bank, keys, set(), text, {}, "neighbors")
        self.assertEqual(set(out), set(keys))
        self.assertLessEqual(size, 16000)
        self.assertEqual(out["u3"][0][0], 1)
        self.assertGreater(out["u3"][0][2], out["u14"][0][2])
