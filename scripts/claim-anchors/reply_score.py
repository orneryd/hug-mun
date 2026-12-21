"""Open the two citation keys only after the reader exits."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save


def tables(out, name):
    runs = {
        r["scope"]: r["answers"]
        for r in map(json.loads, (out / name).read_text().splitlines())
    }
    assert len(runs) == 100
    return runs


def evaluate(s, out):
    reports = tables(out, "refill.jsonl")
    responses = tables(out, "replies.jsonl")
    totals = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        keys = set()
        for i, t in enumerate(turns, 1):
            assert t["role"] in {"user", "assistant"}
            k = t["role"][0] + str(i)
            index[t["id"]].append(k)
            keys.add(k)
        original = ast.literal_eval(labels)
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (cat, q, alt)
            for cat, qs in original.items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        for (cat, q, alt), users, r in zip(
            tasks, reports.pop(scope), responses.pop(scope), strict=True
        ):
            assert q["question"] == alt["question"] and q.get(
                "source_chat_ids"
            ) == alt.get("source_chat_ids")
            status, u = sources(q.get("source_chat_ids"), index)
            a = set()
            if status == "nonuser":
                refs = {index[z][0] for z in flatten(q["source_chat_ids"])}
                a = {k for k in refs if k.startswith("a")}
                u = refs - a
                assert a
            core = set(users["Single2"])
            n = min(200, r["Available"], r["Matches"])
            for arm in ("Adjacent", "Lexical", "Fused"):
                ordered = r[arm] or []
                assert len(ordered) == len(set(ordered)) == n and set(ordered) <= keys
                assert all(k.startswith("a") for k in ordered)
                for depth in (24, 200):
                    read = set(ordered[:depth])
                    for group in ("all", status, cat, scope.split("-")[0]):
                        c = totals[group, depth, arm]
                        c.update(
                            questions=1,
                            eligible=int(bool(a or u)),
                            user_positions=len(core),
                            reply_positions=len(read),
                            short=int(n < depth),
                            empty=int(n == 0),
                            user_refs=len(u),
                            user_hits=len(u & core),
                            reply_refs=len(a),
                            reply_hits=len(read & a),
                            complete=int(bool(a or u) and u <= core and a <= read),
                            missing_user_only=int(bool(u - core) and a <= read),
                            missing_reply_only=int(u <= core and bool(a - read)),
                            missing_both=int(bool(u - core) and bool(a - read)),
                        )
    assert not reports and not responses
    for (group, depth, arm), c in totals.items():
        assert c["eligible"] == sum(
            c[k]
            for k in (
                "complete",
                "missing_user_only",
                "missing_reply_only",
                "missing_both",
            )
        )
        if group == "all":
            assert c["questions"] == 2000 and c["eligible"] == 1733
        elif group == "valid":
            assert c["questions"] == 1444 and c["complete"] == 1231
        elif group == "nonuser":
            assert c["questions"] == 289 and c["reply_refs"] == 2156
    save(
        out / "replies.csv",
        [
            {"group": group, "limit": limit, "method": arm, **c}
            for (group, limit, arm), c in sorted(totals.items())
        ],
    )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
