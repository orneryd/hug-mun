"""Freeze every path before reading references. Only missing dates may change."""

import json
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import LEAN, fit
from joint_trial import infer
from leads_luna import write
from leads_trial import certify
from measure import save
from neighbor_links import role
from reader import digest, load

ARMS = ["self", "near", "far"]
MAIN = ["calendar", *ARMS]


def eligible(r):
    step = abs(r["event"] - r["source"])
    return (
        r["scope"] != ""
        and r["scope"] == r["sourceScope"]
        and min(r["event"], r["source"]) > 0
        and 0 < r["day"] <= date.max.toordinal()
        and r["kind"] == ("self" if not step else "near" if step <= 2 else "far")
        and r["witness"]
        and r["clean"]
    )


def accept(r):
    return (
        r["day"]
        if eligible(r) and r["vote"] == r["want"] and r["want"] in ("A", "P")
        else None
    )


def decide(rows):
    days = list(map(accept, rows))
    known = set(days) - {None}
    day = next(iter(known)) if len(known) == 1 else None
    guarded = day if len({r["day"] for r in rows if eligible(r)}) == 1 else None
    return [days, [day, guarded]]


def proof(program, rows):
    out = subprocess.run(
        ["lean", "--run", str(LEAN.with_name(program + "Main.lean"))],
        input=json.dumps(rows) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(out.stdout)


def attach(base, refs, sides):
    r = dict(base)
    added = {}
    for s, ref in zip("AB", refs):
        if r["day" + s] or s not in sides:
            continue
        rows = sides[s]
        day = decide(rows)[1][0]
        if day:
            link = next(x for x in rows if accept(x) == day)
            assert link["scope"] == r["scope"] and link["want"] == role(ref)
            added[s] = link
    if not added:
        return r, {}
    if len({(x["turn"], x["offset"]) for x in added.values()}) != len(added):
        return r, {}
    for k, x in added.items():
        other = "B" if k == "A" else "A"
        if (
            base["day" + other]
            and base["turn" + other] == x["turn"]
            and base["lo" + other] <= x["offset"] < base["hi" + other]
        ):
            return r, {}
    for k, x in added.items():
        r["day" + k] = x["day"]
        r["clean" + k] = True
        r["plan" + k] = x["want"] == "P"
    if r["dayA"] and r["dayB"] and r["planA"] != r["planB"]:
        return dict(base), {}
    return r, added


def prepare(prior, lab):
    groups = load(lab / "votes.json")
    assert [accept(r) for g in groups for r in g["rows"]] == load(lab / "paths.json")
    sets = {}
    links = []
    for i, arm in enumerate(ARMS):
        for g in groups:
            rows = [r for r in g["rows"] if r["kind"] in ARMS[: i + 1]]
            key = (arm, g["name"], g["side"])
            assert key not in sets
            sets[key] = rows
            days, (day, veto) = decide(rows)
            links.append(
                {
                    "arm": arm,
                    "name": g["name"],
                    "side": g["side"],
                    "candidates": len(days),
                    "eligible": sum(map(eligible, rows)),
                    "accepted": sum(bool(x) for x in days),
                    "conflict": int(len(set(days) - {None}) > 1),
                    "chosen": int(bool(day)),
                    "veto": int(bool(veto)),
                }
            )
    assert proof("Neighbor", list(sets.values())) == [
        decide(rows) for rows in sets.values()
    ]
    save(lab / "links.csv", links)
    selected = load(prior / "selected.json")["broad"]
    proposals = []
    traces = []
    for (name, row), base in zip(
        selected.items(), load(prior / "typed.json")[2::3], strict=True
    ):
        assert name.rsplit("-", 1)[0] == base["scope"]
        for arm in ARMS:
            r, added = attach(
                base, row["refs"], {k: sets.get((arm, name, k), []) for k in "AB"}
            )
            proposals.append(r)
            traces.append({"name": name, "arm": arm, "added": added})
    assert len(proposals) == 600
    verified = proof("Lead", proposals)
    assert verified == list(map(certify, proposals))
    write(lab / "typed.json", proposals)
    write(lab / "trace.json", traces)
    write(lab / "lean.json", verified)
    print(Counter((x["arm"], len(x["added"])) for x in traces))


def render(quant, axes, lab):
    results = load(lab / "cypher.json")
    rows = load(lab / "typed.json")
    assert results == list(map(infer, rows))
    checks = load(lab / "lean.json")
    assert checks == list(map(certify, rows))
    packets = load(lab / "calendar/packets.json")
    source = load(quant / "frozen.json")
    extras = {
        r["name"]: {source[int(i)]["turn"] for i in r["source_ids"].split()}
        for r in csv_rows(quant / "exposure.csv")
    }
    old = {r["name"]: r for r in csv_rows(axes / "decisions.csv")}
    dest = {a: {} for a in ARMS}
    records = []
    for r, tr, (ok, gap), check in zip(
        rows, load(lab / "trace.json"), results, checks, strict=True
    ):
        assert check == [ok, None if gap is None else [gap, *divmod(gap, 7)]]
        name, arm, added = tr["name"], tr["arm"], tr["added"]
        p = packets[name]
        text = p["evidence"]
        if added:
            assert ok
            protect = {
                r["turnA"],
                r["turnB"],
                int(old[name]["start"]),
                int(old[name]["end"]),
            } | extras[name]
            hints = []
            for k, x in added.items():
                protect.update(x["protect"])
                label = "planned" if r["plan" + k] else "observed"
                hints.append(
                    f"{k} T{r['turn' + k]} via T{x['turn']} {label}? {date.fromordinal(x['day'])}"
                )
            if gap is not None:
                hints.append(f"candidate gap {gap} days")
            header = (
                "Possible date links in question order: "
                + ", ".join(hints)
                + ". Check identity and dates.\n"
            )
            text = fit(text, header, protect)
            assert all(
                excerpt(text, t) == excerpt(p["evidence"], t) for t in protect if t
            )
        assert len(text) <= 16000
        dest[arm][name] = p | {"evidence": text}
        records.append(
            {
                "name": name,
                "arm": arm,
                "added": len(added),
                "gap": gap,
                "chars": len(text),
                "changed": int(text != p["evidence"]),
                "packet": digest(text),
            }
        )
    for arm, out in dest.items():
        assert out.keys() == packets.keys()
        (lab / arm).mkdir(exist_ok=True)
        write(lab / arm / "packets.json", out)
    save(lab / "decisions.csv", records)
    print(Counter((r["arm"], r["changed"], r["gap"] is not None) for r in records))


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
