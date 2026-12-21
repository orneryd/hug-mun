"""Read-only replay. Compare each prefix to an independent projection of the source registry."""

import sys, json
from pathlib import Path
from trial import models, walk, start, engine, panel, ARMS, checked
from grade_scope import truth, closed


def sequence(c):
    q = c["req"]
    rows = []
    for j, e in enumerate(c["archive"]):
        r = e["row"]
        if (
            r["scope"] == q["scope"]
            and r["predicate"] == q["predicate"]
            and (q["rule"] == "strict_order" or r["subject"] == q["subject"])
        ):
            rows.append((r["recorded"], j))
    return sorted(rows, key=lambda row: (row[0], f"c{row[1]}"))


def projections(data, output):
    with output.open("w") as f:
        for d, c in zip(data, panel(), strict=True):
            index = sequence(c)
            cut = c["req"]["known"]
            for a in ARMS:
                for r in d["runs"][a]:
                    for b in range(1, 5):
                        opened = [int(k[1:]) for k, _ in r["path"][:b]]
                        seen = set(opened)
                        # Reconstruct the contiguous prefix, including the first unread header.
                        headers = []
                        for t, key in index:
                            headers.append((t, key))
                            if key not in seen or t > cut:
                                break
                        marker = closed(r, b) and r["end"] == "seal"
                        if marker:
                            assert len(headers) == len(index)
                        if closed(r, b) and r["end"] == "cutoff":
                            assert headers[-1][0] > cut
                        expected = (
                            [k for t, k in index if t <= cut] if closed(r, b) else None
                        )
                        print(
                            json.dumps([cut, opened, marker, headers, expected]), file=f
                        )


def verify(root, prior, rank, gguf):
    w, head = models(rank, prior, gguf)
    data = list(map(json.loads, (root / "raw.jsonl").read_text().splitlines()))
    projections(data, root / "traces.jsonl")
    result = dict(
        checks=0,
        unlisted=0,
        unsafe_prefix=[],
        unstable=0,
        missing_from_catalog=[],
        faults={},
    )
    with engine(root / "race") as send:
        for i, (c, d) in enumerate(zip(panel(), data, strict=True)):
            req = c["req"]
            menu = start(send, c)
            result["unstable"] += [x["ID"] for x in menu] != d["menu"]
            menu = sorted(menu, key=lambda h: d["menu"].index(h["ID"]))
            # Dry run only. What would trusting a ranked menu's exhaustion do?
            visible = [e["row"] for e in c["archive"] if e["listed"]]
            pretend = checked(head, dict(req, complete=True), visible, lambda: visible)
            if [pretend["status"], pretend["basis"], pretend["values"]] != c["key"]:
                result["missing_from_catalog"].append(
                    [
                        i,
                        pretend["status"],
                        c["key"][0],
                        pretend["values"] != c["key"][2],
                    ]
                )
            rows = [c["archive"][j]["row"] for t, j in sequence(c) if t <= req["known"]]
            if len(rows) > 3:
                partial = rows[:3]
                unsafe = checked(
                    head, dict(req, complete=True), partial, lambda: partial
                )
                result["unsafe_prefix"].append(
                    [i, unsafe["status"], c["key"][0], unsafe["values"] != c["key"][2]]
                )
            for a in ARMS:
                for rev, record in enumerate(d["runs"][a]):
                    it = iter(record["path"])

                    def repeat(question, opts, idx):
                        pick = next(it, None)
                        if pick is None:
                            return None
                        if pick[0] not in d["menu"]:
                            assert pick[0] == pick[1]
                            return idx
                        return d["menu"].index(pick[0])

                    actual = walk(
                        send, c["question"], req, menu, a, rev, w, head, repeat
                    )
                    assert actual == record
                    assert all(
                        c["archive"][int(key[1:])]["row"]["recorded"] <= req["known"]
                        for key, _ in record["path"]
                    )
                    result["checks"] += 1
            result["unlisted"] += any(
                k not in d["menu"] for k, _ in d["runs"]["cursor"][0]["path"]
            )
            send(dict(op="done"))
        for fault in [
            "gap",
            "fork",
            "stale",
            "foreign",
            "skip",
            "loop",
            "unsealed",
            "omit",
        ]:
            c = list(panel())[10]
            menu = start(send, c, fault)
            item = walk(send, c["question"], c["req"], menu, "cursor", False, w, head)
            send(dict(op="done"))
            if fault == "omit":
                assert (
                    item["end"] == "seal"
                    and item["decision"][0] == "supported"
                    and item["seen"] != truth(c)
                )
            else:
                assert item["end"] == "gap" and item["decision"] == ["unknown", [], []]
            result["faults"][fault] = item
    return result


if __name__ == "__main__":
    print(json.dumps(verify(*map(Path, sys.argv[1:])), indent=1))
