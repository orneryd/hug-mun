import unittest
from itertools import product

from field_reports import signals
from schedule_reads import (
    POLICIES,
    Group,
    actions,
    mask,
    measure_field,
    requested,
    schedule,
)


class Progressive(unittest.TestCase):
    def test_greedy_against_full_recalculation(self):
        for masks in product(range(4), repeat=4):
            gs = [
                Group((j,), j % 2, int(j == 1), m, m if j != 2 else 0, False)
                for j, m in enumerate(masks)
            ]
            for policy in ("dynamic", "no_guide"):
                left = 3
                order = []
                stop = steps = 0
                pool = set(range(4))
                while pool:

                    def key(j, left=left, policy=policy, gs=gs):
                        g = gs[j]
                        return (
                            g.score
                            + (g.guided if policy == "dynamic" else 0)
                            + 3 * (g.hints & left).bit_count(),
                            -j,
                        )

                    i = max(pool, key=key)
                    pool.remove(i)
                    order.append(i)
                    if left & gs[i].witness:
                        left &= ~gs[i].witness
                        steps += 1
                        if not left:
                            stop = len(order)
                self.assertEqual(schedule(gs, 3, policy), (order, stop, left, steps))

    def test_duplicates_yield_to_missing(self):
        a, b = mask(["actor"]), mask(["date"])
        gs = [
            Group((1, 2), 4, 0, a, a, True),
            Group((3,), 3, 0, a, a, True),
            Group((4,), 1, 0, b, b, False),
        ]
        self.assertEqual(schedule(gs, a | b, "dynamic"), ([0, 2, 1], 2, 0, 2))
        self.assertEqual(schedule(gs, a | b, "frozen"), ([0, 1, 2], 3, 0, 2))
        for arm in POLICIES:
            self.assertEqual(sorted(schedule(gs, a | b, arm)[0]), [0, 1, 2])
        # A later citation may repeat a witnessed role.
        self.assertNotIn(1, schedule(gs, a | b, "dynamic")[0][:2])

    def test_missing_data(self):
        self.assertEqual(schedule([], 1, "dynamic"), ([], 0, 1, 0))
        self.assertEqual(measure_field("calendar", "?-2-1"), (mask(["date"]), False))
        self.assertTrue(requested("Who paid for it and when?") & mask(["actor"]))
        self.assertTrue(requested("Who paid for it and when?") & mask(["date"]))
        self.assertEqual(
            schedule([Group((1,), 2, 0, 1, 0, False)], 1, "dynamic"), ([0], 0, 1, 0)
        )
        with self.assertRaises(ValueError):
            schedule([], 1, "madeup")

    def test_hypothetical(self):
        frame = [0, 15, 5, 10, "fix", [0, 4], [11, 15], ["modal_cue"]]
        hits = actions("Mara fixed bike", [frame], {"bike"})
        self.assertEqual(
            hits, [({"bike"}, mask(["actor", "action", "object", "outcome"]), False)]
        )
        frame[-1] = ["question"]
        self.assertFalse(actions("Mara fixed bike", [frame], {"bike"}))

    def test_time_and_conflict(self):
        src = {"pattern": "A?3", "site": ["B"], "minute": 2, "basis": "approximate"}
        other = dict(src, pattern="A23", minute=4)
        self.assertEqual(signals(src, other)[2], mask(["site", "plate"]))
        other["minute"] = 5
        self.assertTrue(signals(src, other)[2] & mask(["after"]))
        other["pattern"] = "A24"
        self.assertEqual(signals(src, other)[2], 0)
