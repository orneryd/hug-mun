"""Verify a single model selection against every feasible fictional trip."""

import json
import sys
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, consensus, domains, inputs, worlds
from clauses import csv_rows
from client import DB
from layout_reader import POLICE, STUDY, body, police
from layout_select import accept
from measure import save, sha
from pair_alignment_graph import history, projection
from reader import digest, load
from repeated_search import STUDY as PRIOR
from role_match_score import report_scores


def readings(rows, start, end):
    active = {}
    for source, tick, value, withdrawn in rows:
        if not start <= tick <= end:
            continue
        active.setdefault(source, set()).add(0 if withdrawn else value)
    return [next(iter(v)) for v in active.values() if len(v) == 1 and 0 not in v]


def vote(values):
    if len(values) < 2:
        return 0
    a, b, *rest = values
    if a == b:
        return a
    return rest[0] if rest and rest[0] in (a, b) else 0


def tests(paths, tags):
    positions = {}
    for i in sorted(paths[0]):
        vehicles = {w[i][0] for w in paths}
        if len(vehicles) < 2:
            continue
        for j in range(min(len(tags[v]) for v in vehicles)):
            chars = {v: ord(tags[v][j]) for v in vehicles}
            if len(set(chars.values())) == len(vehicles):
                positions[i] = (j, chars)
                break
    return positions


def simulate(paths, tags, items, out):
    ids = sorted(paths[0])
    assignments = sorted({tuple(w[i][0] for i in ids) for w in paths})
    questions = tests(paths, tags)
    assert len(questions) == 3 and len(assignments) == 12 and len(paths) == 180
    summary = []
    checks = []
    for n, assignment in enumerate(assignments):
        vehicle = dict(zip(ids, assignment, strict=True))
        truth = {i: c[vehicle[i]] for i, (_, c) in questions.items()}
        cases = [("clean", None, 0, 0)]
        for i, v in truth.items():
            # One representative of any noncandidate character.
            wrong = sorted(set(questions[i][1].values()) - {v}) + [ord("#")]
            for bad in wrong:
                cases.extend([("first", i, 0, bad), ("second", i, 1, bad)])
            cases.extend(
                (kind, i, 0, wrong[0])
                for kind in ("missing", "duplicate", "late", "withdrawn", "two_wrong")
            )
        for kind, index, pos, error in cases:
            result = {}
            naive = {}
            count = 0
            for i, x in truth.items():
                rows = [("a", 1, x, False), ("b", 2, x, False)]
                if i == index:
                    if kind == "missing":
                        rows.pop()
                    elif kind == "duplicate":
                        rows.append(("b", 3, error, False))
                    elif kind == "late":
                        rows[1] = ("b", 4, x, False)
                    elif kind == "withdrawn":
                        rows.append(("b", 3, x, True))
                    elif kind == "two_wrong":
                        rows = [("a", 1, error, False), ("b", 2, error, False)]
                    else:
                        rows[pos] = (rows[pos][0], pos + 1, error, False)
                eligible = readings(rows, 1, 3)
                if len(eligible) == 2 and eligible[0] != eligible[1]:
                    rows.append(("c", 3, x, False))
                    eligible = readings(rows, 1, 3)
                count += len(eligible)
                majority = vote(eligible)
                checks.append([*(eligible + [0] * 3)[:3], majority])

                def resolve(y, chars=questions[i][1]):
                    return next((v for v, t in chars.items() if y == t), "")

                naive[i] = resolve(rows[0][2])
                result[i] = resolve(majority)

            def counts(pred, vehicle=vehicle):
                return [
                    sum(v == vehicle[i] for i, v in pred.items()),
                    sum(bool(v) and v != vehicle[i] for i, v in pred.items()),
                ]

            ok, wrong = counts(result)
            one, bad = counts(naive)
            if kind in ("first", "second", "clean"):
                assert (ok, wrong) == (3, 0) and count <= 7
            elif kind == "two_wrong":
                assert (ok, wrong) == (2, 1)
            else:
                assert (ok, wrong) == (2, 0)
            summary.append(
                {
                    "world": n,
                    "case": kind,
                    "report": items[index]["id"] if index is not None else "",
                    "error": error,
                    "eligible": count,
                    "single_ok": one,
                    "single_wrong": bad,
                    "ok": ok,
                    "wrong": wrong,
                    "unknown": 3 - ok - wrong,
                }
            )
    save(out / "simulated.csv", summary)
    (out / "votes.jsonl").write_text(json.dumps(checks) + "\n")
    print(
        [(items[i]["id"], j + 1, len(c)) for i, (j, c) in questions.items()],
        len(checks),
    )


def graph(notes, base, windows, out):
    items, spec, roads, texts = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, base, out)
    cuts = sorted(
        {r["received"] for r in items.values()}
        | {a[-1] for a in spec["anchors"] if a[-1] > 0}
    )
    stages = {}
    totals = {}
    views = {}
    with DB(base / "probe", out / "history.log") as db:
        db.run(
            "CREATE CONSTRAINT trip_key FOR (h:PossibleTrip) REQUIRE h.trip IS NODE KEY"
        )
        for cut in cuts:
            pool = domains(items, spec["anchors"], roads, cut)
            paths = list(worlds(pool, bad, 0))
            assert paths
            pairs = projection(db, cut, paths) if len(pool) > 1 else {}
            snapshot = stages[cut] = {}
            for (i, j), values in pairs.items():
                pair = items[i]["id"] + "-" + items[j]["id"]
                assert values["same"] == consensus(
                    {str(int(w[i][0] == w[j][0])) for w in paths}
                )
                for kind, value in values.items():
                    snapshot[pair, kind] = {
                        "pair": pair,
                        "kind": kind,
                        "value": value,
                        "tick": cut,
                        "cut": cut,
                    }
            totals[cut] = {"cut": cut, "worlds": len(paths), "recorded": 0}
            for i in pool:
                for stage, when in (
                    ("arrival", items[i]["received"]),
                    ("final", cuts[-1]),
                ):
                    if when == cut:
                        visible = {
                            items[j]["id"]: pairs[tuple(sorted((i, j)))]["same"]
                            for j in sorted(pool)
                            if j != i
                        }
                        views[stage + "-" + items[i]["id"]] = {
                            "cut": cut,
                            "visible": visible,
                            "vehicle": consensus({w[i][0] for w in paths}),
                        }
        history(db, stages, totals)
    save(out / "history.csv", list(totals.values()))
    assert sha(out / "history.csv") == sha(notes / PRIOR / "history.csv")
    (out / "relations.json").write_text(json.dumps(views, sort_keys=True))
    simulate(
        paths,
        {v: t for v, t, _, _, seen in spec["anchors"] if seen <= cuts[-1]},
        items,
        out,
    )


def score(notes, out):
    views = load(out / "relations.json")
    previous = {
        (r["stage"], r["report"]): r
        for r in csv_rows(notes / PRIOR / "reports-run.csv")
    }
    assert sha(out / "answers.csv") == sha(notes / STUDY / "answers.csv")
    locked = {
        r["name"]: r for r in csv_rows(out / "answers.csv") if r["phase"] == "fiction"
    }
    rows = []
    checks = []
    for name, options, data in police(notes):
        stage, i = name.split("-")
        h = digest(body(POLICE, data, options))
        f = out / "answers" / (h + ".json")
        assert locked[name]["request"] == h and sha(f) == locked[name]["sha256"]
        letter = load(f)["text"].strip()
        assert letter == "X" or letter in options
        view = views.pop(name)
        values = view["visible"]
        assert set(options.values()) == set(values)
        agreed = sorted(j for j, v in values.items() if v == "1")
        k = list(options).index(letter) + 1 if letter != "X" else 0
        picked = options.get(letter, "")
        safe = accept(k, len(options), picked in agreed)
        checks.append([k, len(options), int(picked in agreed), safe])
        row = {
            "report": i,
            "stage": stage,
            "cut": view["cut"],
            "vehicle": view["vehicle"],
            "available": len(values),
            "agreed": len(agreed),
            "history": next(iter(agreed), ""),
            "qwen": picked,
            "qwen_safe": picked if safe else "",
            "relation": values.get(picked, ""),
        }
        assert all(
            str(row[key]) == v for key, v in previous[stage, i].items() if key in row
        )
        row["alternative"] = row["qwen_safe"] or row["history"]
        assert bool(row["alternative"]) == bool(row["history"]) and (
            not row["alternative"] or row["alternative"] in agreed
        )
        rows.append(row)
    assert len(rows) == 36 and not views
    save(out / "reports-run.csv", rows)
    report_scores(notes, out, "reports-run.csv", ("qwen",))
    (out / "gates.jsonl").write_text(json.dumps(checks) + "\n")


if __name__ == "__main__":
    {"graph": graph, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
