"""A searchable lead is not sufficient evidence for date arithmetic."""

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from clock_dates import STAMP, D, M, civil
from endpoint_refs import features
from epoch_trial import LEAN, fit
from joint_refs import assertions
from joint_trial import bind, infer
from leads_luna import ARMS, write
from measure import save
from reader import digest, load

RANGE = re.compile(
    rf"^\s*(?:[-*•]\s*)?[*]*({STAMP.pattern}|{M}\s+{D})\s+(?:-|–|—|to)\s+({STAMP.pattern})[*:\s]+(.+)$",
    re.IGNORECASE,
)
END = re.compile(
    r"\b(?:finish\w*|complet\w*|end|deadline|due|finaliz\w*)\b", re.IGNORECASE
)


def scheduled_end(text, ref):
    m = RANGE.fullmatch(text)
    if not m or not END.search(ref) or STAMP.search(m[3]) or "?" in text:
        return 0
    if not features(ref) & features(m[3]):
        return 0
    try:
        stop = civil(m[2])
        start = civil(
            m[1] if STAMP.fullmatch(m[1]) else f"{m[1]}, {date.fromordinal(stop).year}"
        )
    except (ValueError, KeyError):
        return 0
    return stop if start <= stop else 0


def check(scope, row, raw, calendar):
    # Pair identity is frozen before applying the stricter source gate.
    r = bind(scope, row, "assisted", raw)
    bits = {"cleanA": False, "cleanB": False, "planA": False, "planB": False}
    if infer(r)[0]:
        ends = []
        for k, ref in zip("AB", row["refs"], strict=True):
            t = r["turn" + k]
            lo, hi = r["lo" + k], r["hi" + k]
            ok = any(
                x["lo"] == lo and x["hi"] == hi
                for x in assertions(scope, [(t, raw[t])])
            )
            bits["clean" + k] = ok
            end = scheduled_end(raw[t][lo:hi], ref) if ok and calendar else 0
            ends.append(end)
            bits["plan" + k] = bool(end)
        if any(ends):
            # Never silently mix a plan with an observed event.
            r["dayA"], r["dayB"] = ends
    for k in "AB":
        if not bits["clean" + k]:
            r["day" + k] = 0
    return r | bits


def prepare(root, lab):
    selected = load(lab / "selected.json")
    rows = []
    for name in selected["strict"]:
        scope = name.rsplit("-", 1)[0]
        raw = dict(load(root / "inputs" / (scope + ".json")))
        for arm in ARMS:
            src = "strict" if arm == "strict" else "broad"
            rows.append(check(scope, selected[src][name], raw, arm == "calendar"))
    assert len(rows) == 600
    write(lab / "typed.json", rows)
    out = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("LeadMain.lean"))],
        input=json.dumps(rows) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    results = json.loads(out.stdout)
    assert results == [certify(r) for r in rows]
    write(lab / "lean.json", results)
    print(len(results))


def certify(r):
    ready, gap = infer(r)
    if not r["cleanA"] or not r["cleanB"] or r["planA"] != r["planB"]:
        gap = None
    return [ready, None if gap is None else [gap, *divmod(gap, 7)]]


def hint(r, arm, text, raw, gap):
    fragments = []
    for k in "AB":
        t = r["turn" + k]
        span = raw[t][r["lo" + k] : r["hi" + k]]
        assert span in excerpt(text, t)
        fragments.append(f'T{t} "{span[:75]}{"…" if len(span) > 75 else ""}"')
    header = "Possible events in question order: " + " then ".join(fragments) + ". "
    if gap is None:
        return header + "Check dates and event identity.\n"
    if arm != "calendar":
        return header + f"Candidate gap: {gap} days. Check both events.\n"
    label = "Planned ends only" if r["planA"] else "Candidate dates"
    a, b = (date.fromordinal(r["day" + k]) for k in "AB")
    w, d = divmod(gap, 7)
    return (
        header
        + f"{label}: {a} to {b} = {gap} days ({w} whole weeks plus {d} days). Check both events.\n"
    )


def render(root, quant, axes, lab):
    rows = load(lab / "typed.json")
    results = load(lab / "cypher.json")
    assert results == list(map(infer, rows))
    verified = load(lab / "lean.json")
    assert verified == list(map(certify, rows))
    selected = load(lab / "selected.json")
    packets = load(lab / "guarded/packets.json")
    source = load(quant / "frozen.json")
    extras = {
        r["name"]: {source[int(i)]["turn"] for i in r["source_ids"].split()}
        for r in csv_rows(quant / "exposure.csv")
    }
    old = {r["name"]: r for r in csv_rows(axes / "decisions.csv")}
    dest = {a: {} for a in ARMS}
    trace = []
    for j, name in enumerate(selected["strict"]):
        p = packets[name]
        raw = dict(load(root / "inputs" / (name.rsplit("-", 1)[0] + ".json")))
        for i, arm in enumerate(ARMS):
            idx = 3 * j + i
            r = rows[idx]
            ready, gap = results[idx]
            assert verified[idx] == [
                ready,
                None if gap is None else [gap, *divmod(gap, 7)],
            ]
            a, b = r["turnA"], r["turnB"]
            text = p["evidence"]
            if ready:
                protect = {
                    a,
                    b,
                    int(old[name]["start"]),
                    int(old[name]["end"]),
                } | extras[name]
                text = fit(text, hint(r, arm, text, raw, gap), protect)
                assert all(
                    excerpt(text, t) == excerpt(p["evidence"], t) for t in protect if t
                )
            dest[arm][name] = p | {"evidence": text}
            trace.append(
                {
                    "name": name,
                    "arm": arm,
                    "pair": int(ready),
                    "first": a,
                    "second": b,
                    "both_clean": int(r["cleanA"] and r["cleanB"]),
                    "plan": int(r["planA"] and r["planB"]),
                    "gap": gap,
                    "chars": len(text),
                    "changed": int(text != p["evidence"]),
                    "packet": digest(text),
                }
            )
    for arm, items in dest.items():
        (lab / arm).mkdir(exist_ok=True)
        write(lab / arm / "packets.json", items)
    save(lab / "decisions.csv", trace)
    print(
        Counter(
            (x["arm"], x["pair"], x["both_clean"], x["gap"] is not None) for x in trace
        )
    )


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
