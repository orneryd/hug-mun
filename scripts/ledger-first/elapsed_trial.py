"""Frozen date-link inputs and calendar scenarios. No reference dates or rubric text."""

import json
import sys
from datetime import datetime
from pathlib import Path

from clauses import csv_rows
from date_links import Link
from date_links_trial import METHODS, NAME
from elapsed import MODES, bind, elapsed_clock, permitted, representatives
from event_year import consensus, inspect
from event_year_trial import walk
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional
from witness_gate import role

STUDY_ID = "temporal-elapsed"
CLOCK_MODES = ("explicit", "m10", "m720", "m1440")


def world_check(choices, supported, eligible, checks):
    days = consensus(choices)
    checked = days if supported and eligible else None
    checks.append([choices, supported, eligible, days, checked])
    return ("U" if days is None else days, "U" if checked is None else checked)


def clocks(notes, root, lab, checks):
    reports, spec = fictional(notes / "temporal-agreement")
    ref = datetime.fromisoformat(spec["reference"])
    origin = ref.hour * 60 + ref.minute
    prior = {
        (r["report"], r["cut"], r["mode"]): r
        for r in csv_rows(root / "joint/police.csv")
    }
    rows = []
    for r in reports:
        tick = int(r["received"])
        for cut in ("arrival", "final"):
            fixed = prior[r["id"], cut, "explicit"]
            for mode in CLOCK_MODES:
                if mode == "explicit":
                    why = fixed["reason"]
                    gaps = (
                        [tick - int(fixed["minute"])] if fixed["minute"] != "U" else []
                    )
                else:
                    why, gaps = elapsed_clock(r["text"], origin, tick, int(mode[1:]))
                gap, _ = world_check(gaps, mode == "explicit", True, checks)
                minute = tick - gap if gap != "U" else "U"
                if mode == "m720":
                    assert str(minute) == prior[r["id"], cut, "bounded"]["minute"]
                rows.append(
                    {
                        **fixed,
                        "mode": mode,
                        "reason": why,
                        "minute": minute,
                        "delay": gap,
                        "possible": len(gaps),
                    }
                )
    assert len(rows) == 160
    save(lab / "police.csv", rows)


def selected(s, notes, prior, root):
    picks = {
        (r["name"], r["arm"], r["method"]): r
        for r in csv_rows(root / "picks.csv")
        if r["policy"] == "disjoint"
    }
    fields = {
        (scope, t, a, b): [Link(*x) for x in xs]
        for scope, t, a, b, xs in load(root / "links.json")
    }
    for name, arm, bank, targets, _, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = name.rsplit("-", 1)[0]
        choices = [picks.pop((name, arm, m)) for m in METHODS]
        agree = all(choices[0][k] == choices[1][k] for k in ("a", "b", "i", "j"))
        for r in choices:
            meta = {k: r[k] for k in ("name", "arm", "method")}
            if r["allowed"] == "0":
                yield meta, None, None, "absent", None, False, False
                continue
            statements = []
            stamps = []
            ok = True
            for k, h, t in zip("ab", "ij", targets, strict=True):
                i, j = int(r[k]) - 1, int(r[h]) - 1
                x = bank[i]
                stamps.append(tuple(x["dates"][j]))
                statements.append(x)
                if len(x["dates"]) == 1:
                    status = inspect(bank, i, t)[0]
                    ok &= status in ("accepted", "partial", "anchored")
                else:
                    f = fields[scope, x["turn"], x["start"], x["end"]][j]
                    ok &= bool(t and f.kind == role(t) and not f.risk)
            rel, offset = bind(*statements)
            yield meta, *stamps, rel, offset, ok, agree
    assert not picks


def predict(s, notes, prior, root, lab):
    for tag in ("seal.csv", "answer-seal.csv"):
        verify(notes, root, tag, NAME)
    verify(notes, root / "joint", "seal.csv", NAME + "/joint")
    frozen = {
        (r["name"], r["arm"], r["method"]): r
        for r in csv_rows(root / "answers.csv")
        if r["policy"] == "disjoint"
    }
    checks = []
    clocks(notes, root, lab, checks)
    inputs = list(selected(s, notes, prior, root))
    paths = {}
    keys = {}
    for _, a, b, *_ in inputs:
        if (a, b) not in keys:
            keys[a, b] = len(paths)
            paths[keys[a, b]] = representatives(a, b) if a else ()
    print(
        len(inputs), "inputs", sum(map(len, paths.values())), "graph paths", flush=True
    )
    gaps = walk(prior, lab, paths)
    answers = []
    for meta, a, b, rel, offset, eligible, agree in inputs:
        source = frozen.pop(tuple(meta.values()))
        k = keys[a, b]
        full = bool(a and a[0] and b[0])
        record = {
            **meta,
            "relation": rel,
            "both_years": int(full),
            "eligible": int(eligible),
            "agree": int(agree),
        }
        for mode in MODES:
            choices = permitted(a, b, paths[k], gaps[k], rel, offset, mode) if a else []
            distinct = sorted(set(choices))
            supported = (
                full or mode == "evidence" and rel in ("year", "month", "offset")
            )
            raw, checked = world_check(distinct, supported, eligible, checks)
            # Every hypothetical addition is stored separately from the evidence-only rule.
            record[mode] = raw
            record[mode + "_count"] = len(distinct)
            record[mode + "_eligible"] = raw if eligible else "U"
            if mode in ("explicit", "evidence"):
                record[mode + "_checked"] = checked
        assert (
            str(record["explicit"]) == source["mention"]
            and str(record["same"]) == source["conditional"]
        )
        assert str(record["explicit_checked"]) == source["checked"]
        assert (
            record["explicit_checked"] == "U"
            or record["evidence_checked"] == record["explicit_checked"]
        )
        record["confirmed"] = (
            record["evidence_checked"] if agree else record["explicit_checked"]
        )
        answers.append(record)
    assert len(answers) == 800 and not frozen and len(checks) == 6560
    save(lab / "answers.csv", answers)
    (lab / "checks.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "answers.csv",
                "chain.csv",
                "arcs.csv",
                "dated.csv",
                "checks.jsonl",
                "police.csv",
            )
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
