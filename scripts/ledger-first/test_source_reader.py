"""Synthetic controls for the linked-turn reader and evaluator."""

import json
import unittest
from types import SimpleNamespace

import httpx
from reader import digest
from source_reader import ARMS, event, predict, request, timeline
from source_reader_score import outcome, summarize


def candidate(turn=4, year=0, day=208):
    words = ["testing", "due", "by", "TARGET"]
    return event(
        SimpleNamespace(
            turn=turn,
            words=words,
            src={"year": year, "day": day, "role": 4, "condition": ""},
        ),
        {("source", digest(words), "a"): ("test", "bike", "Mara")},
    )


class SourceReader(unittest.TestCase):
    def test_only_selected_turn_once(self):
        a = candidate(year=2024)
        b = candidate(day=201)
        data, sources = timeline(
            "How long?",
            [b, a],
            {4: "Finished Feb 1, due Feb 8 2024.", 9: "Other year 2024."},
        )
        self.assertIsNone(data["candidate_elapsed_days"])
        self.assertIsNone(b["year"])
        self.assertEqual(a["role"], "due")
        self.assertEqual(b["actor"], "Mara")
        self.assertEqual(sources, {"4": "Finished Feb 1, due Feb 8 2024."})
        before, after = [request(data, sources, False, a) for a in ARMS]
        augmented = json.loads(after["messages"][1]["content"])
        self.assertEqual(augmented.pop("sources"), sources)
        after["messages"][1]["content"] = json.dumps(augmented)
        self.assertEqual(before, after)

    def test_calendar_and_missing_turn(self):
        items = [candidate(1, 2024, 301), candidate(4, 2024, 228)]
        raw = {1: "A", 4: "B"}
        data, _ = timeline("q", items, raw)
        self.assertEqual(data["candidate_elapsed_days"], 2)
        data, src = timeline("q", [None, items[0]], raw)
        self.assertIsNone(data["candidate_elapsed_days"])
        self.assertEqual(src, {"1": "A"})
        with self.assertRaises(KeyError):
            timeline("q", items, {1: "A"})

    def test_bounded(self):
        with self.assertRaises(ValueError):
            request({}, {"1": "x" * 16000}, True, "linked")

    def test_reject_malformed_or_truncated(self):
        for answer, finish, control, expected in (
            ("5", "stop", False, "5"),
            ("U", "stop", True, "U"),
            ("5", "stop", True, "invalid"),
            ("1", "length", False, "invalid"),
            ("7 days", "stop", False, "invalid"),
        ):

            def reply(req, answer=answer, finish=finish):
                return httpx.Response(
                    200,
                    json={
                        "choices": [
                            {"message": {"content": answer}, "finish_reason": finish}
                        ],
                        "usage": {"prompt_tokens": 90},
                    },
                )

            with httpx.Client(
                base_url="http://test", transport=httpx.MockTransport(reply)
            ) as client:
                row = predict(client, request({}, {}, control, "timeline"), control)
                self.assertEqual(row["reply"], expected)

    def test_zero_not_unknown_and_support(self):
        self.assertEqual(
            [outcome(x, 0) for x in ("0", "1", "U", "invalid")],
            ["right", "wrong", "withheld", "invalid"],
        )
        report = summarize(
            [
                {"timeline": "withheld", "linked": "right", "match": k, "dated": False}
                for k in ("1", "0", "")
            ],
            "original",
            "strict",
        )
        self.assertEqual(report[0]["withheld"], 3)
        self.assertEqual(report[1]["right"], 3)
        self.assertEqual(
            [report[1][k + "_right"] for k in ("matched", "unmatched", "unmapped")],
            [1, 1, 1],
        )

    def test_distinct_source_terms(self):
        from source_reader_filter import distinct

        queries = [{"shop", "repair"}, {"shop", "pickup"}]
        self.assertTrue(distinct(queries, [{"repair"}, {"pickup"}]))
        self.assertFalse(distinct(queries, [{"shop"}, {"pickup"}]))
        self.assertFalse(distinct(queries, [{"repair"}, {"repair", "pickup"}]))
        self.assertFalse(distinct(queries, [{"pickup"}, {"repair"}]))
        self.assertFalse(distinct(queries, [{"repair"}, set()]))
