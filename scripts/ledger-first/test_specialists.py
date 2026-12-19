import unittest
from itertools import product

from attach_infer import contexts
from group_dates import chunks, packet
from group_words import encode_choice, resolve
from neighbor_trial import proof
from specialist_extract import dispatch_jobs, parts
from specialist_join import allowed, key, reconcile


class SpecialistTests(unittest.TestCase):
    def test_budget_and_mask(self):
        text = "She finished packing on April 2 before the April 8 deadline."
        group = next(
            chunks([("hidden", 22, s, w, text, None) for s, w in contexts(text)])
        )
        base = packet(group, True)[0]
        jobs = parts(group)[0]
        self.assertEqual(sum(r["max_output_tokens"] for r in jobs.values()), 320)
        for job in jobs.values():
            self.assertEqual(job["input"], base["input"])
            self.assertNotIn("April", job["input"])
            self.assertNotIn("hidden", job["input"])

    def test_missing_time(self):
        requests = dispatch_jobs({"text": "Seen earlier", "received": "26"}, ["A"])
        self.assertEqual(sum(x["max_output_tokens"] for x in requests.values()), 160)
        req = requests["time"]
        code = encode_choice(req, "-1|earlier|26")
        self.assertEqual(
            resolve(req, code), {"minute": -1, "time_word": "earlier", "receipt": 26}
        )
        for code in ("-1|-1|26", "-2|0|26"):
            with self.assertRaises(AssertionError):
                resolve(req, code)

    def test_slots(self):
        words = ["Mara", "finished", "packing", "and", "started", "driving"]
        fields = {
            "identity": {
                "D1_action": "started",
                "D1_action2": "finished",
                "D1_event": "driving",
                "D1_event2": "packing",
            },
            "activity": {
                "D1_action": "started",
                "D1_action2": "finished",
                "D1_cue2": "finished",
            },
            "time": {
                "D1_action": "finished",
                "D1_status": 2,
                "D1_action2": "started",
                "D1_status2": 1,
            },
        }

        def read():
            return list(reconcile(1, 1, fields, words, range(1, len(words) + 1)))

        self.assertEqual([r["event"] for _, ok, r, _ in read() if ok], [3, 6])
        self.assertEqual(read()[0][2]["cue"], 2)
        fields["identity"]["D1_action"] = "finished"
        self.assertFalse(any(ok for _, ok, _, _ in read()))
        fields["identity"]["D1_action"] = "started"
        words.append("finished")
        self.assertEqual([x[1] for x in read()], [False, True])
        fields["activity"] = {}
        self.assertEqual([x[2] for x in read()], [{}, {}])

    def test_join_and_clock(self):
        trials = []
        for k in [key(1, 2, 3), key(0, 2, 3), key(1, 0, 3), key(1, 2, 0)]:
            choices = [[], [k], [k, k], [key(2, 2, 3)], [key(1, 1, 3)], [key(1, 2, 4)]]
            for i, a, t in product(choices, repeat=3):
                trials.append({"key": k, "identities": i, "activities": a, "times": t})
        answers = [allowed(t) for t in trials]
        self.assertEqual(sum(answers), 1)
        self.assertEqual(proof("PassJoin", trials), answers)
        clock = {"estimate": 6, "supported": 6, "receipt": 8, "cited": True}
        checks = [{"trial": t, "clock": clock} for t in trials]
        self.assertEqual(proof("PassJoin", checks), [6 * int(x) for x in answers])

    def test_cross_report_citation(self):
        from specialist_audit import supported

        cases = [
            {"source": "a", "proposed": p, "mentioned": m, "earlier": e}
            for p, m, e in product(["a", "b"], [["a", "b"], ["b1"]], [["a", "b"], []])
        ]
        decisions = [supported(x) for x in cases]
        self.assertEqual(sum(decisions), 1)
        self.assertEqual(proof("PassJoin", cases), decisions)
