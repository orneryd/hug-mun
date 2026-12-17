"""Observe Lean decisions at the boundary to a fresh, one-owner NornicDB store."""

import json
import subprocess
import sys
from pathlib import Path

from identity import EXE, kernel, pair, ref
from measure import save


def replay(probe, corpus, queries, log):
    # The earlier storage schema scopes a subject to its private store.
    # Fail closed rather than collapsing owners in the projection.
    if len({x["owner"] for x in log}) != 1 or any(
        x["scope"] != corpus["scope"] for x in log
    ):
        raise ValueError("one scope and one owner per projection")
    approved = [
        {k: v for k, v in row.items() if k not in ("owner", "scope")}
        for row in reversed(log)
    ]
    data = [dict(corpus, changes=approved), *queries]
    out = subprocess.run(
        [probe],
        text=True,
        input="".join(json.dumps(r) + "\n" for r in data),
        capture_output=True,
        check=True,
    )
    return [json.loads(line) for line in out.stdout.splitlines()]


def check(probe, out):
    # The fixture plays the role of independently attested changes.
    corpus, *queries = [
        json.loads(s)
        for s in (EXE.parent.parent / "chainprobe" / "bike.jsonl")
        .read_text()
        .splitlines()
    ]
    owner = "speaker"
    scope = corpus["scope"]
    auth = [dict(x, scope=scope, owner=owner) for x in corpus.pop("changes")]
    anchor = ref(scope, owner, "registry/1", "vehicle", "bike")

    def request(c, **edits):
        obs = ref(scope, owner, c["source"], "vehicle", "bike")
        obs.update(edits)
        return {"pair": pair(anchor, obs), "change": c}

    batch = [request(c) for c in auth]
    rows = []
    with kernel() as gate:

        def apply(name, prior, proposals, approvals, expected, held=False):
            response = gate([], approvals, prior, proposals)
            assert response["held"] is held, name
            result = response["history"]
            assert result == expected, name
            rows.append(
                {
                    "trial": name,
                    "submitted": len(proposals),
                    "before": len(prior),
                    "after": len(result),
                    "held": int(held),
                    "exact_match": 1,
                }
            )
            return result

        wrong_order = [batch[3], batch[2]]
        pending = apply("out_of_order", [], wrong_order, auth, [], held=True)
        apply("out_of_order_retry", pending, wrong_order, auth, [], held=True)
        apply("corrected_order", pending, batch[2:], auth, list(reversed(auth[2:])))
        clean = apply("approved", [], batch, auth, list(reversed(auth)))
        apply("batch_repeat", clean, batch, auth, clean)
        apply("unapproved", [], batch, [], [])
        for k, edits in [
            ("no_binding", {"binding": ""}),
            ("other_bike", {"binding": "bike-two"}),
            ("other_owner", {"owner": "visitor"}),
            ("other_scope", {"scope": "elsewhere"}),
            ("no_source", {"source": ""}),
            ("wrong_source", {"source": "e2.0"}),
        ]:
            apply(k, [], [request(auth[0], **edits)], auth, [])
        wrong = dict(auth[0], value="fixed")
        apply("altered_value", [], [request(wrong)], auth, [])
        apply("reused_id", clean, [request(wrong)], [wrong], clean)
        for name, edits in [
            ("stale", {"revises": "3", "recorded": 11}),
            ("tied_time", {"revises": "4", "recorded": 9}),
            ("future", {"since": 12, "recorded": 11, "revises": ""}),
        ]:
            c = dict(auth[-1], id="5", **edits)
            apply(name, clean, [request(c)], [c], clean)
        restored = apply(
            "rebuild_without_revision", [], batch, auth[:-1], list(reversed(auth[:-1]))
        )
        unverified = [request(c, binding="") for c in auth]
        apply("mixed", [], unverified + batch + unverified, auth, clean)
        expected = [
            json.loads(s)
            for s in (out.parent / "ledger-chain" / "history.jsonl")
            .read_text()
            .splitlines()
        ]
        assert replay(probe, corpus, queries, clean) == expected
        rollback = replay(probe, corpus, queries, restored)
        assert rollback[1:] == [expected[1], expected[2], expected[2], expected[4]]
        save(out / "history.csv", rows)
        (out / "reads.json").write_text(
            json.dumps(
                {
                    "queries": queries,
                    "approved": expected[1:],
                    "without_revision": rollback[1:],
                },
                indent=2,
            )
            + "\n"
        )


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
