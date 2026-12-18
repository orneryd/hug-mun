"""Separate concept routing, resolution and executable, parameter-bound reads."""

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from clauses import csv_rows
from dual_graph import gate
from measure import save
from reader import digest, load
from resolve_refs import rewrite as render_reference
from resolve_refs import visible_names

TOKEN = re.compile(r'"[^"\r\n]+"|[a-zA-Z]+|[0-9]{4}-[0-9]{2}-[0-9]{2}')
MAX = 10**9


def scan(text):
    text = text.strip().removesuffix("?")
    words, names, day = [], [], MAX
    tokens = TOKEN.findall(text)
    if " ".join(tokens) != text:
        return [], [], MAX
    for t in tokens:
        if t.startswith('"'):
            names.append(t[1:-1])
            words.append("#")
        elif t[0].isdigit():
            try:
                day = date.fromisoformat(t).toordinal()
            except ValueError:
                return [], [], MAX
            words.append("@")
        else:
            words.append(t.lower())
    return words, names, day


def request(words, candidates, proposed):
    return {"words": words, "aliases": candidates, "proposal": proposed}


def plan(translate, text, registry, known=MAX):
    words, names, day = scan(text)
    if not names:
        return None
    requests = []
    for name in names:
        ids = registry.get(name, [])
        requests.append(request(words, ids, ids[0] if ids else ""))
    parts = translate(requests)
    if not all(parts):
        return None
    kind, template, _ = parts[0]
    keys = [p[2] for p in parts]
    if len(set(keys)) != len(keys):
        return None
    return {"query": template, "kind": kind, "keys": keys, "known": known, "day": day}


def execute(work, **data):
    run = subprocess.run(
        [str(work / "ask")],
        text=True,
        input=json.dumps(data),
        capture_output=True,
        check=False,
    )
    if run.returncode:
        raise RuntimeError(run.stderr[-900:])
    return json.loads(run.stdout)


def reference_test(work, out, translate):
    rows = []
    for r in csv_rows(out / "references.csv"):
        items = {k: r[k] for k in "AB"}
        visible = visible_names(items, r["earlier"])
        assert (render_reference(items, r["earlier"], r["model"]) or "") == r["rewrite"]
        literal = visible[0] if len(visible) == 1 else "U"
        for method, proposal in [("qwen", r["model"]), ("literal", literal)]:
            words = scan('When did I get "item" back?')[0]
            decision = translate([request(words, visible, proposal)])[0]
            key = decision[2] if decision else "U"
            if method == "qwen":
                assert key == r["bound"]
            answer = None
            if decision:
                rewrite = r["question"].replace(" it ", ' "' + items[key] + '" ')
                if method == "qwen":
                    assert rewrite == r["rewrite"]
                task = plan(translate, rewrite, {n: [n] for n in items.values()})
                result = execute(
                    work,
                    scope="test",
                    entities={items["A"]: [1, 0], items["B"]: [0, 1]},
                    claims=[
                        {"key": n, "source": k, "kind": "return", "turn": i, "day": i}
                        for i, (k, n) in enumerate(items.items(), 1)
                    ],
                    tasks=[task],
                )
                hits = result["Hits"][0]
                assert {x[0] for x in hits} == set(items.values()) and all(
                    x[1:] == ["rrf_hybrid", False] for x in hits
                )
                found = result["Rows"][0]
                assert len(found) == 1 and found[0][0:2] == [items[key], key]
                answer = found[0][2]
            rows.append(
                {
                    "case": r["case"],
                    "mode": r["mode"],
                    "method": method,
                    "target": r["supported"],
                    "bound": key,
                    "day": answer,
                    "correct": answer == {"A": 1, "B": 2, "U": None}[r["supported"]],
                }
            )
    save(out / "bindings.csv", rows)


def route(q):
    text = q.lower()
    if re.search(r"\b(order|sequence|chronolog\w*|timeline)\b", text):
        return (
            "report_order"
            if re.search(
                r"\b(mention\w*|discuss\w*|bring|brought|talk\w*|asked|conversation\w*|shared)\b",
                text,
            )
            else "order_unspecified"
        )
    for name, patt in [
        (
            "elapsed",
            r"how long|how many (?:days|weeks|months|years)|time (?:between|elapsed)",
        ),
        ("quantity", r"how many|how much|total|number of"),
        ("date", r"when|what date|which day"),
        ("explanation", r"why|cause\w*|affect\w*|influenc\w*"),
        ("state", r"currently|current|now|latest|as of|updated"),
        ("summary", r"summari\w*|summary|recap|overview"),
        ("advice", r"suggest\w*|recommend\w*|should|advice"),
    ]:
        if re.search(r"\b(?:" + patt + r")\b", text):
            return name
    return "other"


def audit(work, root, out, translate):
    # Every row gets a diagnostic report read. No topical hit certifies identity.
    report = plan(
        translate, 'When did I mention "candidate"?', {"candidate": ["candidate"]}
    )
    rows = []
    for path in sorted((root / "questions").glob("*.json")):
        questions = load(path)
        trials = load(work / "verified" / path.name)["same"]
        texts = translate(
            [request(scan(q)[0], ["syntax"], "syntax") for q in questions]
        )
        tasks, expected, claims = [], [], {}
        for i, (q, trial, exact) in enumerate(
            zip(questions, trials, texts, strict=True)
        ):
            keys = trial["Hybrid"]
            tasks.append(report | {"keys": keys})
            data = []
            for key in keys:
                for pos in trial["paths"][key]["report"]:
                    turn, offset = map(int, pos[1:].split("."))
                    a = {
                        "key": key,
                        "source": pos,
                        "turn": turn,
                        "pos": offset,
                        "kind": "report",
                    }
                    assert claims.setdefault(pos, a) == a
                    data.append([key, pos, turn, offset, ""])
            data.sort(key=lambda r: (r[2], r[3], r[0], r[1]))
            expected.append(data)
            rows.append(
                {
                    "scope": path.stem,
                    "index": i,
                    "question": digest(q),
                    "route": route(q),
                    "syntax": bool(exact),
                    "candidates": len(keys),
                    "reports": len(data),
                    "result": digest(data),
                }
            )
        result = execute(
            work,
            scope=path.stem,
            entities={k: [] for t in tasks for k in t["keys"]},
            claims=list(claims.values()),
            tasks=tasks,
        )
        assert [x or [] for x in result["Rows"]] == expected, path.name
        print(path.stem, flush=True)
    assert len(rows) == 2000
    save(out / "routing.csv", rows)
    save(
        out / "archetypes.csv",
        [
            {"operation": k, "questions": n}
            for k, n in sorted(Counter(r["route"] for r in rows).items())
        ],
    )


if __name__ == "__main__":
    work, root, out = map(Path, sys.argv[1:])
    with gate("questions") as translate:
        reference_test(work, out, translate)
        audit(work, root, out, translate)
