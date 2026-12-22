"""Artificial strings and controlled spans isolate routing from parsing."""

import unittest
from itertools import permutations

from index_events import Index, compatibility, materialize
from merge_priority import arrange, blend, event_order
from reply_event_lists import union_best


def frame(text, actor="Mara", obj="bike", flags=()):
    def pos(term):
        if not term:
            return []
        a = text.index(term)
        return [a, a + len(term)]

    return [0, len(text), *pos("repaired"), "repair", pos(actor), pos(obj), flags]


class MatchTests(unittest.TestCase):
    def setUp(self):
        q = "Who repaired the bike Monday?"
        self.q = materialize("q", q, frame(q, "Who", flags=("question",)))
        source = "Mara repaired the bike Monday."
        self.r = materialize("r", source, frame(source))

    def test_open_slot(self):
        self.assertEqual(self.q.actor, "")
        self.assertEqual(self.q.obj, "bike")
        self.assertEqual(compatibility(self.q, self.r), (1, 1, 2))
        self.assertEqual(compatibility(self.r, self.r), (2, 1, 3))

    def test_conflict(self):
        for changed in (self.r._replace(actor="lea"), self.r._replace(obj="box")):
            self.assertEqual(compatibility(changed, self.r), "conflict")
        self.assertEqual(compatibility(self.q, self.r._replace(verb="buy")), "verb")

    def test_anchor(self):
        empty = self.q._replace(terms=frozenset(), dates=frozenset(), obj="")
        self.assertEqual(compatibility(empty, self.r), "anchor")
        self.assertEqual(compatibility(self.q._replace(obj=""), self.r), (0, 1, 2))

    def test_index_scope_and_cues(self):
        text = "Mara may not have repaired the bike."
        flags = ["modal_cue", "negative_cue"]
        rows = {k: [frame(text, flags=flags)] for k in ("other", "allowed")}
        index = Index({k: {"content": text} for k in rows}, rows)
        matches = index.search([self.q], {"allowed": "reply"})
        self.assertEqual(list(matches), ["reply"])
        self.assertEqual(matches["reply"][3:], ("allowed", frozenset(flags)))
        self.assertFalse(index.search([self.q], {}))

    def test_no_splice(self):
        text = "Mara repaired the bike."
        rows = {"m": [frame(text, obj=""), frame(text, actor="")]}
        match = Index({"m": {"content": text}}, rows).search([self.r], {"m": "m"})
        self.assertEqual(match["m"][0][0], 1)
        via = {"m": ((1, 0, 0), 0, 0, "parent", frozenset())}
        self.assertEqual(union_best(match, via), match)

    def test_outside_gates(self):
        text = "Lea repaired the car."
        index = Index({"k": {"content": text}}, {"k": [frame(text, "Lea", "car")]})
        reasons = {}
        self.assertFalse(index.search([self.r], {"k": "k"}, reasons))
        self.assertEqual(reasons, {"k": "conflict"})


class QueueTests(unittest.TestCase):
    def test_fallback(self):
        for mode in ("fused", "reserve", "late", "closed"):
            self.assertEqual(arrange(list("abcde"), [], mode, {}), list("abcde"))

    def test_no_change_to_late_membership(self):
        self.assertEqual(set(blend(list("abcde"), list("fed"), "late")), set("abcd"))

    def test_priority(self):
        scores = {k: 13 for k in "abcdef"}
        first = arrange(list("abcde"), ["f"], "fused", scores)
        self.assertEqual(first, list("afbcde"))
        self.assertEqual(scores["f"], 13 + 10**9)
        self.assertEqual(scores["a"], 13)
        self.assertEqual(
            arrange(list("abcde"), ["f"], "fused_four", {"f": 0}), first[:4]
        )

    def test_reserve(self):
        self.assertEqual(blend(list("abcde"), list("fabcd"), "reserve"), list("abcf"))

    def test_path_tie(self):
        evidence = {"a": ((1, 0, 3),), "b": ((1, 0, 3),), "c": ((1, 1, 1),)}
        self.assertEqual(
            event_order(evidence, dict.fromkeys("abc", 0), {"b": 100}), list("cba")
        )

    def test_order_and_set(self):
        lexical = list("abcde")
        for perm in permutations("acefg"):
            for mode in ("fused", "reserve", "late"):
                queue = arrange(lexical, list(perm), mode, dict.fromkeys("abcdefg", 0))
                self.assertEqual(len(queue), len(set(queue)))
                self.assertTrue(set(lexical) <= set(queue) <= set(lexical).union(perm))
                self.assertEqual(queue[4:], [k for k in lexical if k not in queue[:4]])


class GateTests(unittest.TestCase):
    def test_whole_action(self):
        from conservative import assess

        t = "Mara repaired a bike."
        f = frame(t)
        self.assertEqual(assess(t, [[f], [f]]), "agreed")
        self.assertEqual(assess(t, [[f], [frame(t, actor="")]]), "open")
        self.assertEqual(assess(t, [[f], [frame(t, flags=["negative_cue"])]]), "cue")
        self.assertEqual(assess(t, [[f], [frame(t, "bike", "Mara")]]), "disagreement")
        self.assertEqual(assess(t, []), "no_reading")
        self.assertEqual(assess(t, [[]]), "no_event")

    def test_preserve_when_no_extra_terms(self):
        from conservative import prefer
        from owner_rank import Side

        a = Side(1, 1, 1, 1)
        b = Side(1, 1, 2, 2)
        values = {"a": (a, a), "b": (a, b)}
        flags = {"a": (False, False), "b": (True, False)}
        self.assertEqual(prefer(["a", "b"], values, flags, "passage"), ["a", "b"])
        self.assertEqual(prefer(["a", "b"], values, flags, "exchange_raw"), ["b", "a"])
        self.assertEqual(prefer(["a", "b"], values, flags, "whole"), ["b", "a"])


class SpanTests(unittest.TestCase):
    def test_local_offsets_and_conditional_question(self):
        from review_spans import clarification, describe, locate

        t = "🛠.  She  repaired\t it. She repaired it."
        (_, _, _), (a, b, s), (x, y, again) = list(locate(t))
        self.assertEqual(s, again)
        self.assertGreater(x, b)
        dep = frame(s, "She", "it")
        erg = frame(s, "", "")
        note = describe(t, a, b, [[erg]], [dep])
        self.assertEqual(
            [t[slice(*r["span"])] for r in note["references"]], ["She", "it"]
        )
        self.assertEqual(t[slice(*note["readings"][0][0]["predicate"])], "repaired")
        self.assertIsNone(
            clarification(
                t, note, {(t.index("repaired"), "actor")}, context_checked=False
            )
        )
        self.assertIsNone(clarification(t, note, set(), context_checked=True))
        only = clarification(
            t, note, {(t.index("repaired"), "object")}, context_checked=True
        )
        self.assertIn("“it”", only)
        self.assertNotIn("She", only)
        self.assertIsNone(
            clarification(
                t, note, {(t.rindex("repaired"), "object")}, context_checked=True
            )
        )
        with self.assertRaisesRegex(ValueError, "stale"):
            clarification(
                t.replace("She", "Bob"),
                note,
                {(t.index("repaired"), "object")},
                context_checked=True,
            )
        self.assertEqual(
            describe(t, x, y, [[erg]], [dep])["references"][0]["span"], [x, x + 3]
        )

    def test_no_spurious_questions(self):
        from review_spans import clarification, describe

        t = "She repaired it."
        dep = frame(t, "She", "it")
        erg = frame(t, "", "")
        for readings in (
            [],
            [[]],
            [[frame(t, "", "", ["negative_cue"])]],
            [[erg], [frame(t, "She", "", ["modal_cue"])]],
        ):
            note = describe(t, 0, len(t), readings, [dep])
            self.assertIsNone(
                clarification(
                    t, note, {(4, "actor"), (4, "object")}, context_checked=True
                )
            )


class PronounTests(unittest.TestCase):
    def test_same_slot_or_name(self):
        t = "She repaired the bike."
        other = "Mara repaired it."
        named = "Mara repaired the bike."
        q = materialize("q", t, frame(t, "She"))
        rows = {
            "s": [frame(t, "She")],
            "o": [frame(other, obj="it")],
            "n": [frame(named)],
        }
        docs = {k: {"content": v} for k, v in zip(rows, [t, other, named], strict=True)}
        signals = {k: set() for k in ("any_ref", "same_ref", "named_ref")}
        Index(docs, rows).search([q], {k: k for k in docs}, signals=signals)
        self.assertEqual(signals["same_ref"], {"s"})
        self.assertEqual(signals["any_ref"], {"s"})
        self.assertEqual(signals["named_ref"], {"n"})
        self.assertFalse(
            materialize(
                "q", "Who repaired the bike?", frame("Who repaired the bike?", "Who")
            ).refs
        )

    def test_promote_keeps_tail(self):
        self.assertEqual(
            arrange(list("abcde"), ["d", "f"], "same_ref", {"f": 0}, promote=["f"]),
            list("fdabce"),
        )
