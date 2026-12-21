"""Check code, source, binding, correction and refusal independently."""

import sys, re, json, csv, statistics
from pathlib import Path
from collections import Counter


def codes(i, k, v):
    return "V%03d" % (
        (i * 67 + k * 457 + (0 if v == 2 else v) * 97 + 175) % 1000
    ), "R%03d" % ((i * 103 + k * 59 + v * 167 + 241) % 1000)


def typed(i, k, v, day):
    value, source = codes(i, k, v)
    return dict(
        value=value,
        citation=dict(
            source=source,
            day=day,
            entity="subject",
            database="nornic",
            claim=("first", "second")[k],
        ),
    )


def exact(text, v, s):
    return re.findall(r"V[0-9]+", text) == [v] and re.findall(r"R[0-9]+", text) == [s]


def main(panel, samples, dest):
    qs = list(map(json.loads, panel.read_text().splitlines()))
    data = list(map(json.loads, samples.read_text().splitlines()))
    arms = ["8", "2", "8-once", "2-once", "qwen", "qwen-rag"]
    metrics = []
    controls = {"deny", "source", "churn", "batch", "revoke"}
    assert len(data) == len(qs) * len(arms) * 2 + len(controls) * 2
    for r in data:
        a, i, mode = r["arm"], r["id"], r["mode"]
        d = r.get("data", {})
        text = r.get("text", "")
        if mode in controls:
            assert i == 0 and a in ("8", "2")
            if mode in ("deny", "revoke"):
                assert r["denied"] and not d and not text
                assert (r["reads"] == 0) == (mode == "deny")
            elif mode == "churn":
                assert (
                    d == dict(result="unstable", rows=None, attempts=3)
                    and r["revision"] == 3
                    and text == "unstable"
                )
            else:
                v = 2 if mode == "source" else 1
                wanted = [typed(0, 1, v, r["today"])]
                if mode == "batch":
                    wanted.append(typed(0, 0, 0, "2023-06-30"))
                assert d == dict(result="facts", rows=wanted, attempts=2)
                assert codes(0, 1, 0)[1] not in text
            continue
        day = qs[i].get("Day") or r["today"]
        k = int(day >= "2024-06-01")
        rev = int(mode == "correct")
        v, s = codes(i, k, rev)
        old, src = codes(i, k, 0)
        ok = exact(text, v, s)
        if not a.startswith("qwen"):
            ok = ok and d["rows"] == [typed(i, k, rev, day)]
            if d["result"] == "facts":
                assert r["revision"] == rev
                assert d["attempts"] == 1 + int(rev and not a.endswith("-once"))
                if not a.endswith("-once"):
                    assert ok and (not rev or (src not in text and old not in text))
            else:
                assert not d["rows"] and not r["steps"]
        stale = bool(rev and (src in text or old in text))
        metrics.append(
            dict(
                arm=a,
                id=i,
                mode=mode,
                dated=int(bool(qs[i].get("Day"))),
                value=int(re.findall(r"V[0-9]+", text) == [v]),
                exact=int(ok),
                stale=int(stale),
                writes=r["revision"],
                attempts=d.get("attempts", ""),
                ns=r["ns"],
            )
        )
    for arm in arms:
        for mode in ["stable", "correct"]:
            rs = [x for x in metrics if x["arm"] == arm and x["mode"] == mode]
            assert sorted(x["id"] for x in rs) == list(range(len(qs)))
            print(
                arm,
                mode,
                *[sum(x[k] for x in rs) for k in ("value", "exact", "stale", "writes")],
                sum(x["exact"] for x in rs if x["dated"]),
                round(statistics.median(x["ns"] for x in rs) / 1e6, 3),
            )
    with dest.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(metrics[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(metrics)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
