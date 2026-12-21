"""Open the two rubric versions only after all rankings and alternatives are saved."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from attach_score import compatible, reference
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import group_sources, save
from reply_score import tables
from results import verify_police


def assess(s, prior, out, notes):
    prev = s / "claim-anchors-v1/verified"
    graph = {
        g["scope"]: g
        for g in map(json.loads, (out / "native.jsonl").read_text().splitlines())
    }
    plans = json.loads((out / "plans.json").read_text())
    reads = tables(out, "reads.jsonl")
    archive = tables(prev, "exchanges.jsonl")
    full = defaultdict(Counter)
    points = defaultdict(Counter)
    modes = Counter()
    matched_sides = []
    diagnostics = []
    mapping = Counter()
    changes = defaultdict(lambda: defaultdict(list))
    for scope, turns, labels in chats(s, True):
        g = graph.pop(scope)
        fields = g["fields"]
        original = json.loads((prior / "typed" / (scope + ".json")).read_text())
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (k, q, alt)
            for k, z in ast.literal_eval(labels).items()
            for q, alt in zip(z, corrected[k], strict=True)
        ]
        questions = json.loads((out / "input" / (scope + ".json")).read_text())[
            "questions"
        ]
        for j, ((cat, q, alt), plan, hit, wide, pick, question) in enumerate(
            zip(
                tasks,
                plans.pop(scope),
                g["answers"],
                archive.pop(scope),
                reads.pop(scope),
                questions,
                strict=True,
            ),
            1,
        ):
            assert q["question"] == alt["question"] == question["text"] and q.get(
                "source_chat_ids"
            ) == alt.get("source_chat_ids")
            raw = q.get("source_chat_ids")
            status, _refs = sources(raw, index)
            mapping[status] += 1
            for pool, core in [("guided", hit["guided"]), ("archive", wide["back"])]:
                ok = status == "valid" or (pool == "archive" and status == "nonuser")
                target = {index[z][0] for z in flatten(raw)} if ok else set()
                for arm, add in [("baseline", []), *pick[pool].items()]:
                    seen = set(core) | set(add)
                    for k in ("all", cat):
                        full[pool, arm, k].update(
                            total=1,
                            mapped=int(ok),
                            positions=len(seen),
                            added=len(add),
                            complete=int(ok and target <= seen),
                            targets=len(target),
                            found=len(target & seen),
                            all_read=int(len(seen) == len(turns)),
                        )
            if cat != "temporal_reasoning":
                continue
            groups = group_sources(q, turns)
            if not all(any(gp) and all(len(ls) <= 1 for ls in gp) for gp in groups):
                continue
            assert len(groups) == 2 and reference(q) == reference(alt)
            split = plan["operation"] == "interval"
            together = defaultdict(list)
            for i, (group, day) in enumerate(zip(groups, reference(q), strict=True)):
                allowed = {x for bucket in group for x in bucket}
                roles = plan["requests"][i]["roles"] if split else []
                for arm in (
                    "old",
                    "keep",
                    "statement",
                    "role_first",
                    "reserve",
                    "exhaustive",
                ):
                    f = original if arm == "old" else fields
                    ids = (
                        pick["groups"][i]["keep" if arm == "old" else arm]
                        if split
                        else []
                    )
                    good = [
                        z
                        for z in ids
                        if f[z][0] in allowed
                        and compatible([int(x) for x in f[z][2].split("-")], day)
                    ]
                    aligned = [z for z in good if f[z][3] in roles]
                    kinds = {f[z][4] for z in aligned}
                    if arm == "keep" and aligned:
                        modes[f[aligned[0]][4]] += 1
                        matched_sides.append(
                            {
                                "scope": scope,
                                "position": j,
                                "side": i + 1,
                                "intent": plan["requests"][i]["intent"],
                                "ranks": "|".join(
                                    str(ids.index(z) + 1) for z in aligned
                                ),
                                "roles": "|".join(f[z][3] for z in aligned),
                                "modes": "|".join(f[z][4] for z in aligned),
                                "precision": "|".join(f[z][5] for z in aligned),
                            }
                        )
                    stated = bool(kinds & {"statement"})
                    c = points[arm]
                    c.update(
                        endpoints=1,
                        rows=len(ids),
                        matched=int(bool(good)),
                        role=int(bool(aligned)),
                        stated=int(stated),
                        explicit_year=int(any(f[z][5] == "day" for z in aligned)),
                    )
                    together[arm].append((bool(good), bool(aligned), stated))
            for arm, vals in together.items():
                row = {"scope": scope, "position": j, "arm": arm}
                for n, kind in enumerate(("source", "role", "statement")):
                    pair = int(all(z[n] for z in vals))
                    was = int(all(z[n] for z in together["old"]))
                    row[kind] = pair
                    points[arm].update(
                        {
                            kind + "_pairs": pair,
                            kind + "_gain": int(pair > was),
                            kind + "_loss": int(pair < was),
                        }
                    )
                    changes[arm, kind][scope].append(pair - was)
                diagnostics.append(row)
    assert (
        not graph
        and not reads
        and not plans
        and not archive
        and sum(mapping.values()) == 2000
    )
    assert (
        points["old"]["source_pairs"] == 100
        and points["old"]["role_pairs"] == 1
        and points["old"]["endpoints"] == 390
    )
    assert (
        full["guided", "baseline", "all"]["complete"] == 835
        and full["archive", "baseline", "all"]["complete"] == 1461
    )
    for (arm, kind), groups in changes.items():
        data = np.array([(len(x), sum(x)) for x in groups.values()])
        sample = data[
            np.random.default_rng(20261221).integers(len(data), size=(5000, len(data)))
        ].sum(axis=1)
        lo, hi = np.percentile(100 * sample[:, 1] / sample[:, 0], [2.5, 97.5]).round(2)
        points[arm].update({kind + "_low_pp": lo, kind + "_high_pp": hi})
    save(out / "pairs.csv", diagnostics)
    save(out / "aligned.csv", matched_sides)
    save(out / "temporal.csv", [{"arm": k, **v} for k, v in points.items()])
    save(
        out / "recall.csv",
        [
            {"pool": p, "arm": a, "category": k, **c}
            for (p, a, k), c in sorted(full.items())
        ],
    )
    save(
        out / "modes.csv",
        [{"mode": k, "first_compatible": n} for k, n in sorted(modes.items())],
    )
    save(out / "mapping.csv", [mapping])
    verify_police(out, notes)


if __name__ == "__main__":
    assess(*map(Path, sys.argv[1:]))
