import unittest
from itertools import product

from compound_actions import emit, parse_parts, render, resolve
from compound_ingest import build
from compound_trial import expand, query


def read(text, inherit=True):
    return resolve(parse_parts("test", 1, text, 0, len(text)), inherit)


class CompoundTest(unittest.TestCase):
    def test_present_is_not_an_occurrence(self):
        for verb in ("need", "feed", "speed", "proceed", "embed"):
            s = f"I {verb} documents on May 2, 2024 and may call again."
            self.assertEqual(build("test", {1: s})[2], [], verb)

    def test_scheduled_date(self):
        s = "I accepted an invitation and have a video call on April 21, 2024."
        events, _, _ = read(s)
        self.assertEqual([render(x) for x in events], ["i accepted"])
        self.assertEqual(build("test", {1: s})[2], [])

    def test_scope_and_actor(self):
        s = "Mara and I picked up the parcel and she paid and then left."
        events, links, _ = read(s)
        self.assertEqual(
            [render(x) for x in events], ["mara+i picked", "she paid", "she left"]
        )
        self.assertEqual(links, ["1<2"])
        for x in events:
            a = x["actor"]
            self.assertEqual(
                s[a["lo"] : a["hi"]].lower().replace(" and ", "+"), "+".join(a["names"])
            )
        self.assertEqual(len(read(s, False)[0]), 2)
        self.assertEqual(read("I met Sam and Tina.")[0][0]["verb"], "met")
        self.assertEqual(len(read("I bought a hammer and nails.")[0]), 1)

    def test_no_embedded_occurrences(self):
        for s in [
            'She said, "I parked and paid."',
            "If we signed and returned it.",
            "We intend to sign and return it.",
            "Summary: we signed and paid.",
            "I did not arrive and pay.",
        ]:
            self.assertFalse(read(s)[0], s)

    def test_no_cross_scope(self):
        _, _, tests = read("I arrived and parked.")
        t = tests[-1]
        for k, v in [("source", "other"), ("seq", 99), ("hi", 500)]:
            self.assertEqual(emit(t | {"prev": t["prev"] | {k: v}}), (None, ""))
        self.assertEqual(emit(t | {"prev": None}), (None, ""))

    def test_temporal(self):
        for a, b, then in product([1, 2], [1, 2], [True, False]):
            s = (
                f"I departed on May {a}, 2024 and "
                + ("then " if then else "")
                + f"Mara arrived on May {b}, 2024."
            )
            _, links, _ = read(s)
            want = (
                ["0<1"]
                if a < b or a == b and then
                else ["1<0"]
                if a > b and not then
                else []
            )
            self.assertEqual(links, want, s)

    def test_resolve_both_actions(self):
        s = "I opened the library on May 1, 2024 and closed the library on May 5, 2024."
        _, _, candidates, _ = build("test", {1: s})
        self.assertEqual(len(candidates), 2)
        self.assertTrue(candidates[1]["inherited"])
        self.assertEqual(candidates[1]["sources"][-1][1], s)
        item = {"question": "How many days elapsed?", "evidence": "[Turn 1] " + s}
        for arm, answer in [("history", ""), ("explicit", ""), ("inherit", 4)]:
            view = expand({}, candidates, arm, item["evidence"], "test", "test", [])
            out, _ = query(
                "test",
                ["when I opened the library", "when I closed the library"],
                [[1], [1]],
                view,
                item,
            )
            self.assertEqual(out["days"], answer)
            self.assertEqual(out["direct"], int(bool(answer)))
        hidden = expand(
            {},
            candidates,
            "inherit",
            "[Turn 1] " + s.split(" and ")[1],
            "test",
            "test",
            [],
        )
        self.assertEqual(hidden, {})

    def test_parent_is_retained_but_not_used_for_later_date(self):
        from compound_trial import partition

        for predicate, action in [
            ("submitted the contract", "submit"),
            ("have a meeting", None),
        ]:
            raw = "I accepted the invitation and " + predicate + " on March 4, 2024."
            _, ledger, extra, _ = build("case", {5: raw})
            parent = {
                "method": "direct",
                "lo": 0,
                "hi": len(raw),
                "year": 2024,
                "month": 3,
                "day": 4,
                "key": "prior",
            }
            index = {5: [parent]}
            view, log = partition("case", index, ledger)
            self.assertEqual(log[0]["old"], "prior")
            self.assertEqual(len(log), 1)
            self.assertEqual(view[5], [])
            self.assertEqual(index[5], [parent])
            corrected = expand(
                view, extra, "replace", "[Turn 5] " + raw, "case", "q", []
            )
            self.assertEqual(
                [x["action"] for x in corrected[5]], [action] if action else []
            )
            self.assertEqual(
                expand(index, extra, "inherit", "[Turn 5] " + raw, "case", "q", []),
                index,
            )
            self.assertEqual(
                partition("case", {5: [parent | {"day": 2}]}, ledger)[1], []
            )
            self.assertEqual(
                partition("case", {5: [parent | {"method": "offset"}]}, ledger)[1], []
            )

    def test_opaque(self):
        self.assertEqual(
            read("The nurse handed me a note and the doctor agreed.")[0][1]["actor"][
                "names"
            ],
            ["the_doctor"],
        )
        self.assertFalse(read("It happened and they left.")[0])
        self.assertFalse(read("I planned to open and close the library.")[0])
        self.assertEqual(
            [render(x) for x in read("I received a map and the revised schedule.")[0]],
            ["i received"],
        )

    def test_question_after_schedule(self):
        from compound_trial import partition

        raw = (
            "I've accepted the offer and have a phone call on May 7, what should I ask?"
        )
        _, ledger, extra, _ = build("case", {1: raw})
        parent = {
            "method": "direct",
            "lo": 0,
            "hi": raw.index(","),
            "year": 0,
            "month": 5,
            "day": 7,
            "key": "old",
        }
        remaining, log = partition("case", {1: [parent]}, ledger)
        self.assertEqual(remaining[1], [])
        self.assertFalse(extra)
        self.assertEqual(log[0]["eligible"], 0)
        self.assertFalse(
            build("case", {1: "Did I accept the offer and book an interview?"})[1]
        )

    def test_schedule_participant(self):
        from compound_schedule import appointments, lookup

        text = "I submitted the forms and have a dental appointment on May 2, 2025."
        entries = list(appointments("example", 7, text, 0, len(text)))
        packet = "[Turn 7] " + text

        def find(q):
            return lookup(q, [7], packet, entries)

        self.assertEqual(len(entries), 1)
        self.assertIsNotNone(find("my dental appointment"))
        self.assertFalse(find("my dental appointment")["occurred"])
        for q in (
            "her dental appointment",
            "my missed dental appointment",
            "my dental appointment was held",
            "my eye appointment",
            "when I attended my dental appointment",
        ):
            self.assertIsNone(find(q), q)
        for altered in (
            text.replace("and have", "and Mara has"),
            text.replace("and have", "and cancelled"),
            text.replace("May 2, 2025", "Thursday"),
        ):
            self.assertEqual(
                list(appointments("example", 7, altered, 0, len(altered))), []
            )
        self.assertIsNone(lookup("my dental appointment", [], packet, entries))
        self.assertIsNone(
            lookup("my dental appointment", [7], "[Turn 7] dental appointment", entries)
        )
        self.assertIsNone(lookup("my dental appointment", [7], packet, entries * 2))
