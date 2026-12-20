"""Three visible firsthand sources per condition. No answer key at preparation."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from layout_reader import police
from layout_reports import graph
from measure import save, sha
from prewrite import STUDY
from reader import digest, load
from reopen_source_reader import size
from role_match_score import report_scores
from single_event import STUDY as PRIOR
from single_event import make, menus, pick


def admit(old, eligible, bank):
    byid = {x[0]: x for x in old}
    ids = sorted(eligible)
    order = list(dict.fromkeys([k for k in byid if k in eligible] + ids + list(byid)))[
        :3
    ]
    return [byid[k] if k in byid else [k, *bank[k][0][:3]] for k in order]


def prepare(notes, base, windows, out):
    graph(notes, base, windows, out)
    views = load(out / "relations.json")
    original = load(base / "graph/fiction.json")[1]
    assert len(original) == 20
    folder = out / "pack"
    folder.mkdir()
    old_keys = {
        r["name"]: r["request"]
        for r in csv_rows(notes / PRIOR / "inputs.csv")
        if r["name"] in views
    }
    texts = {
        int(r["id"][1:]): r["text"]
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    rows = []
    files = set()
    options = []
    for name, visible, data in police(notes):
        flags = views[name]["visible"]
        assert set(flags) == set(visible.values())
        bank = {int(k[1:]): original[str(int(k[1:]))] for k in sorted(flags)}
        event = data["target"]
        old, p, _ = next(menus(bank, [event], True))
        assert old_keys.pop(name) == (digest(p) if p else "")
        eligible = {int(k[1:]) for k in flags if flags[k] == "1"}
        new = admit(old, eligible, bank)
        for arm, menu in (("lex", old), ("graph", new)):
            if out.name == "context":
                for k, a, b, text in menu:
                    assert texts[k][a:b] == text
                menu = [[k, 0, len(texts[k]), texts[k]] for k, _, _, _ in menu]
            req = make(event, menu, True)
            h = digest(req) if req else ""
            if req:
                assert size(req) <= 16000
                f = folder / (h + ".json")
                f.write_text(json.dumps(req))
                files.add(f)
                rows.append({"name": name, "arm": arm, "request": h})
            options.append([name, arm, h, menu])
    assert not old_keys and len(options) == 72
    (out / "options.json").write_text(json.dumps(options))
    save(out / "reader.csv", rows)
    files.update(
        out / k for k in ("options.json", "reader.csv", "history.csv", "relations.json")
    )
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in sorted(files)],
    )
    print(len(rows), len({r["request"] for r in rows}))


def score(notes, out):
    assert out.name in ("police", "context")
    verify(notes, out, "seal.csv", STUDY + "/" + out.name)
    assert sha(out / "answers.csv") == sha(notes / STUDY / out.name / "answers.csv")
    answers = {}
    for r in csv_rows(out / "answers.csv"):
        f = out / "answers" / (r["request"] + ".json")
        assert sha(f) == r["sha"]
        answers[r["request"]] = load(f)
    views = load(out / "relations.json")
    table = {}
    for name, arm, h, options in load(out / "options.json"):
        a = answers[h] if h else {"finish": "empty", "text": ""}
        selection = pick(options, a["text"], a["finish"])
        stage, i = name.split("-")
        view = views[name]
        flags = view["visible"]
        eligible = [k for k in sorted(flags) if flags[k] == "1"]
        row = table.setdefault(
            name,
            {
                "stage": stage,
                "report": i,
                "available": len(flags),
                "cut": view["cut"],
                "history": next(iter(eligible), ""),
                "vehicle": view["vehicle"],
            },
        )
        row[arm + "_size"] = len(options)
        row[arm + "_reachable"] = int(any(f"r{x[0]:02}" in eligible for x in options))
        for mode, x in ((arm, next(iter(options), None)), (arm + "_model", selection)):
            key = f"r{x[0]:02}" if x else ""
            assert not key or key in flags
            row[mode] = key
            row[mode + "_safe"] = key if key in eligible else ""
    save(out / "links.csv", list(table.values()))
    report_scores(notes, out, "links.csv", ("lex", "graph", "lex_model", "graph_model"))


if __name__ == "__main__":
    {"build": prepare, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
