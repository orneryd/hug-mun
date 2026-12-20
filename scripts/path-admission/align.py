"""Align already offered statements to an ordered list. Never invent a source."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save, sha
from reader import load
from role_match_score import records
from timeline_axes import keywords

MODES = ("independent", "forward", "reuse", "reverse")


def choose(turns, mode):
    if mode not in MODES or any(not row for row in turns):
        raise ValueError("unknown order or absent offers")
    if mode == "independent":
        return (0,) * len(turns)
    # At each last turn keep the highest summed reciprocal rank, then
    # the most covered lines, then prefer earlier and higher ranked choices.
    frontier = {None: (0, 0, ())}
    for row in turns:
        nxt = {}
        for last, (score, count, path) in frontier.items():
            for j, turn in enumerate(row):
                t = -turn if mode == "reverse" else turn
                if last is not None and (t < last or (t == last and mode != "reuse")):
                    continue
                value = (score + 12 // (j + 1), count + 1, path + (-j,))
                nxt[t] = max(nxt.get(t, value), value)
            skip = (score, count, path + (-4,))
            nxt[last] = max(nxt.get(last, skip), skip)
        frontier = nxt
    return tuple(-k if k != -4 else None for k in max(frontier.values())[2])


def inputs(saved, notes):
    verify(notes, saved, "four-seal.csv", "event-equivalence")
    groups = defaultdict(dict)
    for name, i, arm, offers in load(saved / "four.json"):
        assert i not in groups[name, arm] and 1 <= len(offers[2]) <= 4
        groups[name, arm][i] = offers[2]
    return groups


def select(saved, notes, out):
    rows = []
    for (name, arm), lines in inputs(saved, notes).items():
        ids = sorted(lines)
        turns = [[int(entry[0][1:]) for entry in lines[i]] for i in ids]
        results = {m: choose(turns, m) for m in MODES}
        for j, i in enumerate(ids):
            rows.append(
                dict(
                    name=name,
                    arm=arm,
                    i=i,
                    **{
                        m: -1 if results[m][j] is None else results[m][j] for m in MODES
                    },
                )
            )
    assert len(rows) == 4234
    save(out / "decisions.csv", rows)
    save(
        out / "alignment-seal.csv",
        [{"file": "decisions.csv", "sha256": sha(out / "decisions.csv")}],
    )


def grade(s, saved, notes, out):
    verify(notes, out, "alignment-seal.csv", "path-admission")
    candidates = inputs(saved, notes)
    choices = {
        (r["name"], r["arm"], int(r["i"])): r for r in csv_rows(out / "decisions.csv")
    }
    old = {
        (r["name"], r["arm"], int(r["i"])): r
        for r in csv_rows(notes / "event-equivalence/four-detail.csv")
    }
    pos = defaultdict(dict)
    for r in csv_rows(saved / "matched.csv"):
        pos[r["name"]][int(r["i"])] = int(r["j"])
    rows = []
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        for arm in ("prior", "direct"):
            for i, j in pos[name].items():
                key = name, arm, i
                hits = [
                    measure(
                        groups, [ref[j]], {k: [keywords(bank[k][idx][2][l:h])]}, True
                    )[1]
                    for k, idx, l, h in candidates[name, arm][i]
                ]
                assert hits[0] == int(old[key]["answer_one"]) and max(hits) == int(
                    old[key]["answer_any"]
                )
                for m in MODES:
                    choice = int(choices[key][m])
                    rows.append(
                        {
                            "name": name,
                            "arm": arm,
                            "i": i,
                            "mode": m,
                            "baseline": hits[0],
                            "any": max(hits),
                            "selected": choice,
                            "strict": hits[choice] if choice >= 0 else 0,
                            "fallback": hits[max(0, choice)],
                        }
                    )
    assert len(rows) == 396 * len(MODES)
    save(out / "lines.csv", rows)
    result = []
    for arm in ("prior", "direct"):
        for m in MODES:
            part = [r for r in rows if r["arm"] == arm and r["mode"] == m]
            data = {
                r["name"] + "." + str(r["i"]): (r["baseline"], r["fallback"])
                for r in part
            }
            assert len(data) == 198
            result.append(
                dict(
                    arm=arm,
                    mode=m,
                    all_skips=sum(
                        r["arm"] == arm and int(r[m]) < 0 for r in choices.values()
                    ),
                    skips=sum(r["selected"] < 0 for r in part),
                    changed=sum(r["selected"] > 0 for r in part),
                    **{
                        k: sum(r[k] for r in part)
                        for k in ("strict", "fallback", "any")
                    },
                    **paired(data),
                )
            )
    save(out / "alignment.csv", result)


if __name__ == "__main__":
    {"select": select, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
