"""Report what the text dates imply separately from what happened."""

import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from claim_scope_score import numeric, sources
from clauses import csv_rows
from event_year import AGO, CLOCK, RELAY, alternatives, clock_reading, consensus
from event_year_score import police
from event_year_trial import walk
from joint_refs import ASK
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional
from witness_gate import role


def literal_clock(text, ref, received, bounded):
    if RELAY.search(text):
        return "relay", None
    literal = " ".join(m[0] for pat in (CLOCK, AGO) for m in pat.finditer(text))
    return clock_reading(literal, ref, received, bounded)


def predict(s, notes, prior, lab):
    folder = lab / "mentions"
    folder.mkdir()
    assert sha(lab / "seal.csv") == sha(notes / "temporal-event-scope/seal.csv")
    for row in csv_rows(lab / "seal.csv"):
        assert sha(lab / row["file"]) == row["sha256"]
    base = [x for x in csv_rows(lab / "answers.csv") if x["policy"] == "baseline"]
    options = [x for x in csv_rows(lab / "options.csv") if x["policy"] == "baseline"]
    picks = {
        (x["name"], x["arm"], x["method"]): x
        for x in csv_rows(prior / "answer-decisions.csv")
    }
    checks = {x["scope"]: x["hash"] for x in csv_rows(lab / "graphs.csv")}
    last = None
    cases = []
    details = []
    paths = {}
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            file = lab / "roles" / (scope + ".json")
            assert sha(file) == checks.pop(scope)
            keys = {(t, a, b): v for t, a, b, v in load(file)}
            last = scope
        meta = {"name": n, "arm": arm, "policy": "mention"}
        for k, seq in enumerate(lists):
            for i in seq:
                x = bank[i]
                if len(x["dates"]) == 1:
                    options.append(
                        {
                            **meta,
                            "side": k,
                            "choice": i + 1,
                            "mention": 1,
                            "state": "explicit" if x["dates"][0][0] else "partial",
                        }
                    )
        for method in ("qwen", "first"):
            row = picks[n, arm, method]
            points = []
            for k, side in enumerate("ab"):
                i = int(row[side]) - 1
                if i < 0 or len(bank[i]["dates"]) != 1:
                    points.append(None)
                    continue
                x = bank[i]
                a, b, kind, risk = keys[x["turn"], x["start"], x["end"]][0]
                points.append(x["dates"][0])
                details.append(
                    {
                        "name": n,
                        "arm": arm,
                        "method": method,
                        "side": k,
                        "turn": x["turn"],
                        "lo": x["start"] + a,
                        "hi": x["start"] + b,
                        "asked": role(targets[k]) if targets[k] else "unknown",
                        "kind": kind,
                        "flag": int(risk),
                        "question": int(bool(ASK.match(x["text"]) or "?" in x["text"])),
                    }
                )
            paths[len(cases)] = alternatives(*points) if row["a"] != row["b"] else []
            cases.append(({**meta, "method": method}, all(x and x[0] for x in points)))
    assert len(cases) == 800 and not checks
    values = walk(prior, folder, paths)
    answers = []
    for r in base:
        r["explicit"] = r.pop("checked")
        answers.append(r)
    for i, (meta, full) in enumerate(cases):
        value = consensus(values[i])
        answers.append(
            {
                **meta,
                "explicit": value if full and value is not None else "U",
                "conditional": value if value is not None else "U",
            }
        )
    save(folder / "answers.csv", answers)
    save(folder / "options.csv", options)
    save(folder / "details.csv", details)
    reports, spec = fictional(notes / "temporal-agreement")
    texts = {x["id"]: x for x in reports}
    ref = datetime.fromisoformat(spec["reference"])
    clocks = []
    for r in csv_rows(lab / "local/police.csv"):
        src = texts[r["report"]]
        reason, tick = literal_clock(
            src["text"],
            ref.hour * 60 + ref.minute,
            int(src["received"]),
            r["mode"] == "bounded",
        )
        clocks.append(
            {**r, "reason": reason, "minute": tick if tick is not None else "U"}
        )
    save(folder / "police.csv", clocks)
    save(
        folder / "seal.csv",
        [
            {"file": f, "sha256": sha(folder / f)}
            for f in (
                "answers.csv",
                "options.csv",
                "details.csv",
                "police.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
            )
        ],
    )


def score(s, notes, prior, lab):
    folder = lab / "mentions"
    assert sha(folder / "seal.csv") == sha(
        notes / "temporal-event-scope/mentions/seal.csv"
    )
    for row in csv_rows(folder / "seal.csv"):
        assert sha(folder / row["file"]) == row["sha256"]
    hits = sources(s, notes, prior, folder, ("baseline", "mention"))
    numeric(s, notes, prior, folder, hits, "explicit")
    details = defaultdict(list)
    for row in csv_rows(folder / "details.csv"):
        details[row["name"], row["arm"], row["method"]].append(row)
    groups = defaultdict(Counter)
    for row in csv_rows(folder / "changes.csv"):
        if row["mode"] != "expanded":
            continue
        pair = details[row["name"], row["arm"], row["method"]]
        assert len(pair) == 2 and row["before"] == "withheld"
        key = tuple(row[k] for k in ("view", "arm", "method", "column", "after"))
        counts = groups[key]
        counts["n"] += 1
        counts["matched"] += int(row["matched"])
        counts["question"] += any(x["question"] == "1" for x in pair)
        counts["flagged"] += any(x["flag"] == "1" for x in pair)
        counts["role_difference"] += any(x["asked"] != x["kind"] for x in pair)
    save(
        folder / "attributes.csv",
        [
            dict(zip(("view", "arm", "method", "column", "outcome"), k, strict=True))
            | dict(c)
            for k, c in sorted(groups.items())
        ],
    )
    police(notes, folder)
    truth = {x["id"]: x for x in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = []
    for name in ("global", "local", "mentions"):
        cases = csv_rows(lab / name / "police.csv")
        for cut in ("arrival", "final"):
            for mode in ("explicit", "bounded"):
                totals = Counter()
                for x in cases:
                    y = truth[x["report"]]
                    if x["cut"] != cut or x["mode"] != mode or y["origin"] != y["id"]:
                        continue
                    for col in ("minute", "truth_minute"):
                        totals[col] += x["minute"] != "U" and x["minute"] == y[col]
                    totals["answered"] += x["minute"] != "U"
                counts.append({"scope": name, "cut": cut, "mode": mode, **totals})
    save(folder / "clock-sources.csv", counts)


if __name__ == "__main__":
    {"score": score, "predict": predict}[sys.argv[1]](*map(Path, sys.argv[2:]))
