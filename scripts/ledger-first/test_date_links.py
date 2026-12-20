import unittest

from date_links import choose, links, observation, scores


def pick(text, target):
    return choose(scores(text, links(text), target))


class DateLinks(unittest.TestCase):
    def test_deadline(self):
        t = "I finished testing on February 1, 2025 before the deadline of February 8, 2025."
        a, b = links(t)
        self.assertEqual([a.kind, b.kind], ["O", "D"])
        self.assertEqual(t[a.a : a.b], "February 1, 2025")
        self.assertEqual(pick(t, "testing completed"), 1)
        self.assertEqual(pick(t, "testing deadline"), 2)

    def test_actions(self):
        t = "I bought a bicycle on July 2 and I sold a kettle on July 9."
        self.assertEqual(pick(t, "sold kettle"), 2)
        self.assertEqual(pick(t, "bought bicycle"), 1)
        self.assertEqual(pick(t, "work"), 0)
        self.assertEqual(pick(t, ""), 0)

    def test_range(self):
        for mid in ["from July 2 to July 9", "between July 2 and July 9"]:
            t = "Testing ran " + mid + "."
            self.assertTrue(all(r.risk and r.kind == "B" for r in links(t)))
            self.assertEqual(pick(t, "testing started"), 1)
            self.assertEqual(pick(t, "testing finished"), 2)
            self.assertEqual(pick(t, "testing"), 0)

    def test_uncertainty(self):
        for t in (
            "Did work begin on July 2 and finish on July 3?",
            "Correction: submitted July 2, not July 3.",
            "Maybe I finished July 2 or July 3.",
        ):
            self.assertEqual([r.risk for r in links(t)], [True, True])

    def test_list(self):
        self.assertEqual(
            pick("Meetings on June 4, June 8 and June 9.", "meeting dates"), 0
        )
        self.assertEqual(choose([]), 0)
        self.assertEqual(choose([2, 0, 2]), 0)
        self.assertEqual(choose([0, 1]), 2)

    def test_clock(self):
        for text, expected in [
            ("I saw a van at 9:03 PM and reported it at 9:10 PM.", ("selected", 3)),
            ("I called at 9:10 PM and saw a van at 9:03 PM.", ("selected", 3)),
            ("I saw it at 9:03 PM and saw it at 9:10 PM.", ("conflict", None)),
            ("I saw it around 9:03 PM and reported at 9:10 PM.", ("qualified", None)),
            ("I reported it at 9:10 PM.", ("report_only", None)),
            ("I am relaying a sighting at 9:03 PM.", ("relay", None)),
            ("Correction: saw it at 9:03 PM.", ("correction", None)),
            ("I saw it at 9:03.", ("unspecified", None)),
            ("I saw it at 9:30 PM.", ("future", None)),
            ("I saw it yesterday.", ("unknown", None)),
        ]:
            self.assertEqual(
                observation(text, links(text, clock=True), 21 * 60, 12, False),
                expected,
                text,
            )

    def test_unrelated_caution(self):
        from date_links import clock_links

        for text, expected in [
            ("I saw a car at 9:05 PM. The plate was unclear.", ("selected", 5)),
            ("I reported it at 9:09 PM. I saw a car at 9:05 PM.", ("selected", 5)),
            ("I saw a car around 9:05 PM. The plate was clear.", ("qualified", None)),
            ("I saw a car at 9:05 PM. Actually at 9:08 PM.", ("correction", None)),
            ("I saw a car at 9:05 PM. I saw a van at 9:08 PM.", ("conflict", None)),
        ]:
            self.assertEqual(
                observation(text, clock_links(text), 21 * 60, 12, False), expected, text
            )

    def test_two_pairs(self):
        from date_links_alternatives import retain

        self.assertEqual(retain(None, None, None), [])
        self.assertEqual(retain((1, 2), (2, 3), (1, 2)), [(1, 2), (2, 3)])
        self.assertEqual(retain((1, 2), (2, 3), (4, 5)), [(1, 2), (4, 5)])

    def test_conflict_policy(self):
        from date_links_joint import resolve

        a, b, c = (1, 2, 1, 1), (1, 3, 1, 1), (1, 1, 1, 2)
        self.assertEqual(resolve(a, b, True, [c], True), a)
        self.assertEqual(resolve(a, b, False, [c], False), (0, 0, 0, 0))
        self.assertEqual(resolve(a, b, False, [c], True), c)
        self.assertEqual(resolve(a, b, False, [c, b], True), (0, 0, 0, 0))
        self.assertEqual(resolve(a, (1, 0, 1, 0), False, [], True), a)
