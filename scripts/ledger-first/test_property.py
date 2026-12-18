"""Constructed controls only, independent of BEAM answers."""

import unittest

from chain_read import render
from dual_graph import gate
from property_ingest import bind, features, participants, request
from property_select import select


def event(text):
    return features(
        text, {"actor": "I", "target": "", "occurrence": "happened", "intent": "report"}
    )


class Roles(unittest.TestCase):
    def test_components(self):
        self.assertEqual(
            participants("The red bike’s chain cost $19."), ("red bike", "chain", False)
        )
        self.assertEqual(
            participants("The chain on my red bike cost $19."),
            ("red bike", "chain", False),
        )
        self.assertEqual(
            participants("The price of my bike was $130."), ("bike", "", False)
        )
        self.assertTrue(
            participants("My bike's brake and my car's wheel both failed.")[2]
        )
        self.assertTrue(participants("The chain's chain broke.")[2])
        self.assertEqual(participants("I took it to the shop."), ("", "", False))

    def test_roles_and_reports(self):
        texts = [
            "The red bike's chain cost $19.",
            "The blue bike's chain cost $31.",
            "The red bike's chain did not cost $19.",
            "The red bike's chain will cost $19.",
            "The red bike's chain cost $19 and $31.",
            "The red bike's chain cost $19 with a price of $20.",
            "The red bike's chain cost $19 in 2023.",
            "The red bike's chain cost $19 but the blue bike's seat was free.",
            "The cost is $19.",
            "They failed to replace the red bike's chain for $19.",
        ]
        source = {str(i): text for i, text in enumerate(texts)}
        rows = {k: event(t) for k, t in source.items()}
        with gate("property") as apply:
            bind("shop", rows, source, apply)
        self.assertEqual(
            [k for k, a in rows.items() if any(v[3] for v in a["values"])], ["0", "1"]
        )
        self.assertNotEqual(rows["0"]["participant"], rows["1"]["participant"])
        self.assertTrue(rows["2"]["negative"])
        self.assertEqual(rows["2"]["units"], ["$"])
        self.assertEqual(len(rows["4"]["values"]), 2)
        self.assertEqual(rows["6"]["dates"], ["2023"])
        self.assertFalse(rows["3"]["reported"])

    def test_fail_closed(self):
        text = "The bike's brake cost $20."
        row = event(text)
        req = request("shop", "e1.1", text, row, row["values"][0])
        with gate("property") as apply:
            answers = apply(
                [
                    req | patch
                    for patch in (
                        {"stop": 80},
                        {"scope": ""},
                        {"event": ""},
                        {"exact": False},
                        {"part": "bike"},
                        {"explicitPart": False},
                    )
                ]
            )
            self.assertTrue(
                all(
                    not valid and not candidate for valid, (_, candidate) in answers[:4]
                )
            )
            self.assertEqual(answers[4:], [[True, [False, False]]] * 2)
            with self.assertRaises(ValueError):
                bind("shop", {"e": row}, {"e": text.replace("20", "21")}, apply)


class Selection(unittest.TestCase):
    def setUp(self):
        self.paths = {
            k: {"Turn": turn, "Offset": j, "ID": k, "Next": "", "Quote": text}
            for j, (k, turn, text) in enumerate(
                [
                    (
                        "a",
                        1,
                        "A note about a routine visit to the city and the shop yesterday.",
                    ),
                    ("b", 1, "The blue bike's chain cost $30."),
                    ("c", 1, "The red bike's chain cost $19."),
                    ("d", 2, "Keep this report."),
                    ("e", 1, "Initial value 23."),
                ]
            )
        }
        self.records = {k: event(self.paths[k]["Quote"]) for k in ("b", "c", "e")}
        with gate("property") as apply:
            bind(
                "shop",
                self.records,
                {k: v["Quote"] for k, v in self.paths.items()},
                apply,
            )
        self.index = {1: ["a", "b", "c", "e"], 2: ["d"]}

    def test_correct_subject_and_amount(self):
        q = "What did the red bike's chain cost?"
        self.paths["a"]["Quote"] = "A routine visit to the shop."
        cap = len(render(self.paths, ["c", "d", "e"]))
        picks, stats = select(
            self.paths, self.index, self.records, ["a", "d", "e"], q, cap, "R"
        )
        self.assertEqual(set(picks), {"c", "d", "e"})
        self.assertEqual(stats["removed"], 1)
        self.assertEqual(stats["candidates"], 1)
        self.assertEqual(stats["added"], 1)

    def test_preserve_turns_digits_and_cap(self):
        original = ["a", "d", "e"]
        cap = len(render(self.paths, original))
        for allow in (True, False):
            picks, stats = select(
                self.paths,
                self.index,
                self.records,
                original,
                "red bike cost",
                cap,
                "R",
                allow,
            )
            self.assertTrue({"d", "e"} <= set(picks))
            self.assertLessEqual(len(render(self.paths, picks)), cap)
            self.assertEqual(stats["removed"], int(allow))

    def test_append_limit(self):
        paths = {
            i: {"Turn": 1, "Offset": i, "ID": i, "Next": "", "Quote": str(i)}
            for i in range(33)
        }
        rows = {i: event(str(i)) for i in paths}
        with gate("property") as apply:
            bind(
                "shop",
                rows,
                {i: str(i) for i in paths},
                lambda batch: apply(
                    [req | {"event": str(req["event"])} for req in batch]
                ),
            )
        selected, stats = select(
            paths, {1: list(paths)}, rows, [0], "which", 16000, "D"
        )
        self.assertEqual(selected, list(range(25)))
        self.assertEqual(stats["added"], 24)
