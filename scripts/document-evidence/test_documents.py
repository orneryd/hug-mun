"""Constructed preservation checks. No legal entailment or numeric inference."""

import unittest

from index_docs import enrich, pick, rank
from score_docs import contrast


def prose(*sentences):
    return [(str(j), text, None) for j, text in enumerate(sentences)]


class Context(unittest.TestCase):
    def test_scoped_alias(self):
        for name in ("North", "East"):
            units = prose(f"“Carrier” means {name}.", "Carrier paid.")
            texts, links = enrich(units)
            self.assertEqual(texts[1], "Carrier paid. " + name)
            self.assertEqual(links, {1: 0})
        self.assertEqual(enrich(prose("Carrier paid.")), (["Carrier paid."], {}))

    def test_ambiguous_and_forward(self):
        alias = '"Carrier" means East.'
        for units in (
            prose(alias, '"Carrier" means North.', "Carrier paid."),
            prose("Carrier paid.", alias),
            prose(alias, "Carriers paid."),
        ):
            self.assertEqual(enrich(units), ([t for _, t, _ in units], {}))

    def test_keep_modifiers_and_reported_payment(self):
        statements = [
            "Carrier must pay.",
            "Carrier paid.",
            "Carrier did not pay.",
            "Carrier expects to pay.",
            "Carrier must pay if approved.",
        ]
        units = prose('"Carrier" means East.', *statements)
        texts, links = enrich(units)
        self.assertEqual(texts[1:], [s + " East" for s in statements])
        self.assertEqual(links, dict.fromkeys(range(1, 6), 0))
        self.assertEqual([t for _, t, _ in units][1:], statements)

    def test_forecast_and_actual(self):
        headers = ["Metric", "Actual", "Forecast"]
        row = ["Sales", "6", "10"]
        units = [
            ("h", " | ".join(headers), None),
            ("a", " | ".join(row), ("h", headers, row)),
        ]
        txt, links = enrich(units)
        self.assertEqual(
            txt[1], "Sales | 6 | 10 Metric = Sales | Actual = 6 | Forecast = 10"
        )
        self.assertEqual(links, {1: 0})
        self.assertEqual(pick(units, [1, 0], 30), (["a"], 30))

    def test_no_future_or_fallback(self):
        def call(req):
            self.assertEqual(req["Links"], [["d1", "d0"]])
            return {"Live": req["Links"], "Flat": ["d1", "d0"], "Joint": None}

        rows = list(rank(call, prose("north", "east"), [("0", "east")], 32000))
        self.assertEqual([r["picks"] for r in rows], [["1", "0"], [], ["1", "0"], []])
        self.assertTrue(all(not r["picks"] for r in rank(None, [], [("0", "")], 16000)))

    def test_paired_denominator(self):
        o = {"a": {"picks": []}, "b": {"picks": ["id"]}}
        c = contrast(
            [(1, set(), o), (2, {"id"}, o), (2, {"id", "missing"}, o)], "a", "b"
        )
        self.assertEqual(
            (c["clusters"], c["wins"], c["pp"], c["low"], c["high"]), (1, 1, 50, 50, 50)
        )
