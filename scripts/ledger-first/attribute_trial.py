"""Question-blind pair replay on the frozen inventory, plus direct transfer cases."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attribute_gate import assess, decision, index
from clauses import csv_rows
from measure import save, sha
from neighbor_trial import proof
from premise_ingest import mentions
from semantic_ingest import cases, prepare, shortlist, verify

STATES = ("blocked", "provisional", "verified")


def transfer(fixture):
    for x in csv_rows(fixture):
        raw = {1: x["premise"], 2: x["report"]}
        rows = [
            a
            for t, s in raw.items()
            for a in mentions(x["case"], t, s, "guarded")
            if a["kind"] != "request"
        ]
        assert [a["kind"] for a in rows] == ["premise", "report"]
        yield x["case"], raw, [a | {"id": i} for i, a in enumerate(rows)], True


def explain(e, answer):
    bad, gaps, code, joint = answer

    def names(flags):
        return " ".join(f["name"] for f, k in zip(e["fields"], flags, strict=True) if k)

    return {
        "state": STATES[code],
        "joint": joint,
        "conflicts": names(bad),
        "gaps": names(gaps),
        **{k: v for k, v in e.items() if k != "fields"},
    }


def run(prev, lab, notes):
    baseline = notes.parent / "temporal-semantic"
    old = prev / "full/links.csv"
    assert sha(old) == sha(baseline / "links.csv")
    links = defaultdict(list)
    for item in csv_rows(old):
        links[item["scope"]].append(item)
    trace = []
    check = []
    targets = []
    for partition, records in (
        ("transfer", transfer(notes / "transfer.csv")),
        ("prior", cases(prev / "source", baseline / "fixtures.csv")),
    ):
        for name, raw, rows, demo in records:
            fixed = partition == "transfer"
            lane = "transfer" if fixed else ("prior" if demo else "beam")
            if not fixed and name not in links:
                continue
            orig = prepare(rows, raw)
            oi = {a["id"]: a for a in orig}
            views = [index(rows, raw, x) for x in (False, True)]
            choices = [{"p": 0, "r": 1, "vote": "-"}] if fixed else links.pop(name)
            for item in choices:
                i, j = int(item["p"]), int(item["r"])
                before = verify(oi[i], oi[j], orig, item["vote"])[0]
                if not fixed:
                    for k in ("rule", "joint"):
                        assert str(before[k]) == item[k]
                record = {
                    "scope": name,
                    "p": i,
                    "r": j,
                    "demo": int(demo),
                    "set": lane,
                    "vote": item["vote"],
                    "old_rule": before["rule"],
                    "old_joint": before["joint"],
                }
                if fixed:
                    record["old_candidate"] = bool(shortlist(oi[i], orig))
                    record["new_candidate"] = bool(
                        shortlist(views[1][0][i], views[1][0].values())
                    )
                for label, (found, groups) in zip(("clip_", ""), views, strict=True):
                    p, r = found[i], found[j]
                    e = assess(p, r, groups)
                    result = decision(e, item["vote"])
                    check.append({"e": e, "vote": item["vote"]})
                    targets.append(result)
                    record.update({label + k: v for k, v in explain(e, result).items()})
                    if not label:
                        record.update(
                            {
                                "rule": result[2] == 2,
                                "conflict": result[2] == 0,
                                "p_added": p["extra_end"] - p["hi"],
                                "r_added": r["extra_end"] - r["hi"],
                            }
                        )
                trace.append(record)
    assert not links and len(trace) == 2082
    for start in range(0, len(check), 250):
        actual = proof("Attributes", check[start : start + 250])
        expected = targets[start : start + 250]
        assert actual == expected, next(
            ((a, b) for a, b in zip(actual, expected) if a != b), len(actual)
        )
    for lane in ("transfer", "prior", "beam"):
        rows = [r for r in trace if r["set"] == lane]
        for x in rows:
            x.setdefault("old_candidate", "")
            x.setdefault("new_candidate", "")
        print(
            lane,
            len(rows),
            Counter((x["clip_state"], x["state"]) for x in rows),
            "joint",
            sum(x["joint"] for x in rows),
        )
    save(lab / "links.csv", trace)
    save(notes / "links.csv", trace)
    (notes / "attributes-axioms.txt").write_bytes(
        (lab / "build/attributes-axioms.txt").read_bytes()
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
