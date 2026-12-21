"""After the primary trial, challenge the index against a separate source receipt map."""

import sys, json
from pathlib import Path
from trial import models, engine, walk, panel, ARMS
from verify import sequence


def check(root, prior, rank, gguf):
    w, head = models(rank, prior, gguf)
    data = list(map(json.loads, (root / "raw.jsonl").read_text().splitlines()))
    clean = misses = future = 0
    checks = []

    def project(req, result, chain, source):
        opened = [int(k[1:]) for k, _ in result["path"]]
        accepted = (
            [k for t, k in source if t <= req["known"]]
            if result["end"] in ("seal", "cutoff")
            else None
        )
        checks.append([req["known"], opened, True, chain, source, accepted])

    with engine(root / "race") as send:
        for i, c in enumerate(panel()):

            def start(drop="", both=False):
                return send(
                    dict(
                        query=c["question"],
                        req=c["req"],
                        archive=c["archive"],
                        guard=True,
                        drop=drop,
                        both=both,
                    )
                )

            menu = start()
            order = data[i]["menu"]
            menu.sort(key=lambda h: order.index(h["ID"]))
            for arm in ARMS:
                for rev, original in enumerate(data[i]["runs"][arm]):
                    choices = iter(original["path"])

                    def repeat(q, opts, k):
                        item = next(choices, None)
                        if item is None:
                            return None
                        return order.index(item[0]) if item[0] in order else k

                    result = walk(
                        send, c["question"], c["req"], menu, arm, rev, w, head, repeat
                    )
                    assert result == original, (i, arm, result, original)
                    clean += 1
            send(dict(op="done"))
            for tick, key in sequence(c):
                menu = start(f"c{key}")
                result = walk(
                    send, c["question"], c["req"], menu, "cursor", False, w, head
                )
                send(dict(op="done"))
                project(
                    c["req"],
                    result,
                    [(t, k) for t, k in sequence(c) if k != key],
                    sequence(c),
                )
                if tick <= c["req"]["known"]:
                    assert result["end"] == "gap" and result["decision"] == [
                        "unknown",
                        [],
                        [],
                    ], (i, key, result)
                    misses += 1
                else:
                    # The guard may conservatively block on a later header mismatch.
                    assert not result["decision"][2] or result["decision"] == c["key"]
                    future += 1
            if i == 10:
                menu = start("c" + str(sequence(c)[1][1]), True)
                blind = walk(
                    send, c["question"], c["req"], menu, "cursor", False, w, head
                )
                send(dict(op="done"))
                assert (
                    blind["decision"][0] == "supported"
                    and c["key"][0] == "contradiction"
                )
                truncated = sequence(c)[:1]
                project(c["req"], blind, truncated, truncated)
    assert len(checks) == 94
    with (root / "drop.jsonl").open("w") as f:
        for row in checks:
            print(json.dumps(row), file=f)
    return dict(
        clean=clean, omissions_blocked=misses, later_controls=future, both_missing=blind
    )


if __name__ == "__main__":
    print(json.dumps(check(*map(Path, sys.argv[1:])), indent=1))
