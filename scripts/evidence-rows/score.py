"""Score returned fields after freezing blind reads. No answer model."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from attach_score import compatible, reference
from dialogue_pack import chats
from measure import group_sources, save
from reader import load


def score(s, out):
    plans = load(out / "plans.json")
    sums = defaultdict(Counter)
    route = Counter()
    rows = []
    reasons = Counter()
    roles_present = Counter()
    status = Counter()
    paired = defaultdict(lambda: defaultdict(list))
    with (out / "pages.jsonl").open() as f:
        pages = {r["scope"]: r for r in map(json.loads, f)}
    budgets = {a: Counter() for a in ("5", "10", "25", "exhaustive", "inventory")}
    traces = {}
    with (out / "native.jsonl").open() as a, (out / "choices.jsonl").open() as b:
        for x, y in zip(a, b, strict=True):
            g = json.loads(x)
            r = json.loads(y)
            assert r["scope"] == g["scope"]
            traces[g["scope"]] = (g, r)
    for scope, turns, labels in chats(s, True):
        g, r = traces.pop(scope)
        questions = load(out / "input" / (scope + ".json"))["questions"]
        corrected = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        tasks = [
            (cat, q, alt)
            for cat, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        for j, ((cat, q, alt), plan, res, hit) in enumerate(
            zip(tasks, plans.pop(scope), r["choices"], g["answers"], strict=True), 1
        ):
            assert q["question"] == alt["question"] == questions[j - 1][
                "text"
            ] and q.get("source_chat_ids") == alt.get("source_chat_ids")
            route[cat, plan["operation"], plan["field"]] += 1
            status["queries"] += 1
            status["no_guided_hit"] += not hit["reached"]
            status["no_new_link"] += hit["before"] == len(hit["base"])
            for side in res:
                if "all" not in side:
                    continue
                status["field_requests"] += 1
                status["no_candidate"] += not side["all"]["total"]
                status["multiple_values"] += side["all"]["distinct"] > 1
                status["truncated"] += side["all"]["omitted"] > 0
            if cat != "temporal_reasoning":
                continue
            groups = group_sources(q, turns)
            if not all(
                any(group) and all(len(opts) <= 1 for opts in group) for group in groups
            ):
                continue
            assert len(groups) == 2 and reference(q) == reference(alt)
            parsed = plan["operation"] == "interval"
            match = {}
            paired_hits = {a: [] for a in budgets}
            for i, (refs, day) in enumerate(zip(groups, reference(q), strict=True)):
                src = {k for bucket in refs for k in bucket}

                def ok(row, src=src, day=day):
                    return (
                        row[0] in src
                        and row[1] == "date"
                        and compatible(list(map(int, row[2].split("-"))), day)
                    )

                full = [z for z, f in enumerate(g["fields"]) if ok(f)]
                chunks = pages[scope]["pages"][j - 1][i] if parsed else []
                roles = plan["requests"][i]["roles"] if parsed else []
                for name, counts in budgets.items():
                    if name == "inventory":
                        ids = range(len(g["fields"]))
                        right = full
                    else:
                        limit = None if name == "exhaustive" else int(name) // 5
                        ids = [z for page in chunks[:limit] for z in page]
                        right = [z for z in ids if z in full]
                    role = any(g["fields"][z][3] in roles for z in right)
                    suggested = role or any(
                        (pages[scope]["hints"][z] or {}).get("suggested_role") in roles
                        for z in right
                    )
                    counts.update(
                        with_hint=int(suggested),
                        endpoints=1,
                        examined=len(ids),
                        found=int(bool(right)),
                        aligned=int(role),
                    )
                    paired_hits[name].append((bool(right), role, suggested))
                vals = {
                    "scope": scope,
                    "position": j,
                    "side": i + 1,
                    "parsed": int(parsed),
                    "day_key": int(bool(day)),
                    "source_available": int(any(f[0] in src for f in g["fields"])),
                    "stored": int(bool(full)),
                }
                for arm in ["base", "guided", "all"]:
                    options = res[i][arm]["picks"] if parsed else []
                    good = [z for z in options if z in full]
                    roles = plan["requests"][i]["roles"] if parsed else []
                    if arm == "all":
                        matched = [g["fields"][z] for z in good]
                        if matched:
                            labeled = any(row[3] != "unknown" for row in matched)
                            cue = labeled or any(pages[scope]["hints"][z] for z in good)
                            roles_present[int(bool(roles)), int(labeled), int(cue)] += 1
                        if not day:
                            gap = "no_reference_day"
                        elif not full:
                            gap = "no_source_day_row"
                        elif not parsed:
                            gap = "no_interval_plan"
                        elif not good:
                            gap = "missing_in_five"
                        elif not roles:
                            gap = "no_request_role"
                        elif any(f[3] in roles for f in matched):
                            gap = "aligned"
                        elif all(f[3] == "unknown" for f in matched):
                            gap = "unknown_source_role"
                        else:
                            gap = "different_role"
                        reasons[gap] += 1
                        vals["diagnosis"] = gap
                    vals[arm] = int(bool(good))
                    c = sums[arm]
                    c.update(
                        mapped=1,
                        parsed=int(parsed),
                        stored=int(bool(full)),
                        any_row=int(bool(options)),
                        top1=int(bool(good and options[0] in good)),
                        top5=int(bool(good)),
                        role_compatible=int(
                            any(g["fields"][z][3] in roles for z in good)
                        ),
                        prefix_compatible=int(
                            any(r["roles"][z] in roles for z in good)
                        ),
                        complete_day=int(any(g["fields"][z][5] == "day" for z in good)),
                    )
                    if i == 0:
                        match[arm] = bool(good)
                    else:
                        match[arm] &= bool(good)
                rows.append(vals)
            for name, hits in paired_hits.items():
                budgets[name].update(
                    pairs=int(all(x for x, _, _ in hits)),
                    with_hint_pairs=int(all(x for _, _, x in hits)),
                    aligned_pairs=int(all(x for _, x, _ in hits)),
                )
            for arm, value in match.items():
                sums[arm].update(
                    pairs=int(value),
                    won=int(value and not match["base"]),
                    lost=int(not value and match["base"]),
                )
                paired[arm][scope].append(int(value) - int(match["base"]))
    assert not plans and not traces and sum(route.values()) == 2000 and len(rows) == 390
    results = []
    for arm, c in sums.items():
        data = np.array([(len(v), sum(v)) for v in paired[arm].values()])
        sample = data[
            np.random.default_rng(20261221).integers(len(data), size=(5000, len(data)))
        ].sum(axis=1)
        lo, hi = np.percentile(100 * sample[:, 1] / sample[:, 0], [2.5, 97.5]).round(2)
        results.append({"arm": arm, **c, "low_pp": lo, "high_pp": hi})
    assert budgets["5"]["pairs"] == sums["all"]["pairs"]
    save(out / "pages.csv", [{"rows_per_endpoint": k, **v} for k, v in budgets.items()])
    save(out / "coverage.csv", results)
    save(out / "matches.csv", rows)
    save(
        out / "routes.csv",
        [
            {"category": k, "operation": o, "field": f, "n": n}
            for (k, o, f), n in sorted(route.items())
        ],
    )
    save(out / "audit.csv", [status])
    assert sum(roles_present.values()) == sums["all"]["top5"]
    save(
        out / "roles.csv",
        [
            {"request_role": q, "source_role": r, "source_or_cue": c, "endpoints": n}
            for (q, r, c), n in sorted(roles_present.items())
        ],
    )
    save(
        out / "diagnosis.csv",
        [{"stage": k, "n": n} for k, n in sorted(reasons.items())],
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
