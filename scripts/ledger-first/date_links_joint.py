"""Exploratory search for complementary links in both frozen shortlists."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from date_links import Link, choose, clock_links, phase, scores
from date_links_graph import project
from date_links_score import score
from date_links_trial import METHODS, NAME, police, write_answers
from event_year import alternatives, inspect
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional
from witness_gate import role

POLICIES = ("single", "local", "veto", "shared")


def candidates(lists, bank, targets, groups):
    found = []
    if not all(targets):
        return found
    for k in sorted(set(lists[0]) & set(lists[1])):
        group = groups.get(k)
        if not group:
            continue
        i, j = [choose(scores(bank[k]["text"], group, t)) for t in targets]
        if not i or not j or i == j:
            continue
        left, right = group[i - 1], group[j - 1]
        roles = tuple(map(role, targets))
        phases = tuple(map(phase, targets))
        contrast = roles[0] != roles[1] and roles == (left.kind, right.kind)
        boundary = phases[0] * phases[1] == -1 and phases == (left.phase, right.phase)
        if contrast or boundary:
            found.append((k + 1, k + 1, i, j))
    return found


def resolve(local, other, protected, candidates, allow):
    if protected:
        return local
    if allow and len(candidates) == 1:
        return candidates[0]
    if any(a and b and a != b for a, b in zip(local[:2], other[:2], strict=True)):
        return (0, 0, 0, 0)
    return local


def predict(s, notes, prior, root):
    verify(notes, root, "seal.csv", NAME)
    lab = root / "joint"
    lab.mkdir()
    reports, _ = fictional(notes / "temporal-agreement")
    records = [
        (
            ("fiction", int(r["id"][1:]), 0, len(r["text"])),
            r["text"],
            clock_links(r["text"]),
        )
        for r in reports
    ]
    police(notes, project(prior, lab, records), lab)
    graph = {
        (scope, t, a, b): [Link(*x) for x in xs]
        for scope, t, a, b, xs in load(root / "links.json")
    }
    old = {
        (x["name"], x["arm"], x["method"], x["policy"]): tuple(
            int(x[k]) for k in ("a", "b", "i", "j")
        )
        for x in csv_rows(root / "picks.csv")
    }
    checks = []
    decisions = []
    paths = {}
    for name, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = name.rsplit("-", 1)[0]
        groups = {
            i: graph[scope, x["turn"], x["start"], x["end"]]
            for i, x in enumerate(bank)
            if len(x["dates"]) > 1
        }
        common = candidates(lists, bank, targets, groups)
        variants = {}
        for method in METHODS:
            local = old[name, arm, method, "local"]
            other = old[name, arm, "first" if method == "qwen" else "qwen", "local"]
            protected = all(idx - 1 not in groups for idx in local[:2])
            dissent = any(
                a and b and a != b for a, b in zip(local[:2], other[:2], strict=True)
            )
            for policy in POLICIES:
                if policy in ("single", "local"):
                    choice = old[name, arm, method, policy]
                else:
                    choice = resolve(
                        local, other, protected, common, policy == "shared"
                    )
                    checks.append(
                        [
                            list(local),
                            protected,
                            dissent,
                            common,
                            policy == "shared",
                            choice,
                        ]
                    )
                a, b, i, j = choice
                allow = bool(
                    i
                    and j
                    and (a != b or policy == "shared" and choice in common and i != j)
                )
                full = ok = allow
                stamps = []
                if allow:
                    for n, z, t in zip((a, b), (i, j), targets, strict=True):
                        item = bank[n - 1]
                        d = item["dates"][z - 1]
                        full &= bool(d[0])
                        if n - 1 in groups:
                            r = groups[n - 1][z - 1]
                            ok &= bool(t and r.kind == role(t) and not r.risk)
                        else:
                            ok &= inspect(bank, n - 1, t)[0] == "accepted"
                        stamps.append(d)
                key = choice, allow
                if key not in variants:
                    variants[key] = len(paths)
                    paths[variants[key]] = alternatives(*stamps) if allow else []
                decisions.append(
                    (
                        {
                            "name": name,
                            "arm": arm,
                            "method": method,
                            "policy": policy,
                            "a": a,
                            "b": b,
                            "i": i,
                            "j": j,
                            "allowed": int(allow),
                        },
                        variants[key],
                        ok,
                        full,
                    )
                )
    assert len(checks) == 1600 and len(decisions) == 3200
    (lab / "joint.json").write_text(json.dumps(checks))
    save(lab / "picks.csv", [r for r, *_ in decisions])
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("picks.csv", "police.csv", "joint.json")
        ],
    )
    write_answers(prior, lab, paths, decisions)
    baseline = [
        r for r in csv_rows(root / "answers.csv") if r["policy"] in ("single", "local")
    ]
    assert baseline == [
        r for r in csv_rows(lab / "answers.csv") if r["policy"] in ("single", "local")
    ]
    print(len(baseline), "prior answers reproduced")


if __name__ == "__main__":
    s, notes, prior, root = map(Path, sys.argv[2:])
    if sys.argv[1] == "predict":
        predict(s, notes, prior, root)
    elif sys.argv[1] == "score":
        score(s, notes, prior, root / "joint", POLICIES, NAME + "/joint")
    else:
        raise ValueError(sys.argv[1])
