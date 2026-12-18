"""Rejoin selected assertions to the original reports and replay the typed gate."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import LEAN, fit
from joint_refs import allowed, hide, pairs, strong
from measure import save
from reader import digest, load
from resolve_trial import stated

ARMS = ("independent", "apart", "joint", "assisted")


def choose(row, arm):
    l, r = row["left"], row["right"]
    if arm == "independent":
        candidates = pairs(l[:1], r[:1])
    elif arm == "apart":
        candidates = pairs(l, r, False)
    else:
        candidates = row["options"]
        assert candidates == pairs(l, r)
    locked = arm != "assisted" or strong(candidates)
    vote = 0 if locked else row["vote"]
    slot = (1 if locked else vote) if candidates else 0
    assert 0 <= slot <= len(candidates)
    return candidates, slot, locked, vote


def infer(x):
    a, b = x["slotA"], x["slotB"]
    slot = 1 if x["locked"] else x["vote"]
    ok = (
        0 < a == b == slot <= x["size"]
        and x["scope"] != ""
        and x["scopeA"] == x["scope"] == x["scopeB"]
        and x["distinctText"]
        and x["turnA"] > 0
        and x["turnB"] > 0
        and all(0 <= x["lo" + k] < x["hi" + k] <= x["len" + k] for k in "AB")
        and (
            x["turnA"] != x["turnB"]
            or (
                x["withinTurn"]
                and x["lenA"] == x["lenB"]
                and (x["hiA"] <= x["loB"] or x["hiB"] <= x["loA"])
            )
        )
    )
    i, j = x["dayA"], x["dayB"]
    return [ok, j - i if ok and 0 < i <= j <= 3652059 else None]


def bind(scope, row, arm, raw):
    opts, slot, locked, vote = choose(row, arm)
    entry = {
        "scope": scope,
        "size": len(opts),
        "slotA": slot,
        "slotB": slot,
        "vote": vote,
        "locked": locked,
        "withinTurn": arm != "apart",
        "distinctText": False,
    }
    for k in "AB":
        entry["scope" + k] = ""
        for key in ("turn", "lo", "hi", "len", "day"):
            entry[key + k] = 0
    if not slot:
        return entry
    pair = opts[slot - 1]
    a, b = pair["a"], pair["b"]
    assert allowed(a, b, arm != "apart")
    entry["distinctText"] = a["text"].casefold() != b["text"].casefold()
    for k, item in zip("AB", (a, b), strict=True):
        for key in ("scope", "turn", "lo", "hi"):
            entry[key + k] = item[key]
        entry["len" + k] = len(raw[item["turn"]])
    assert infer(entry)[0]
    for k, item, ref in zip("AB", (a, b), row["refs"], strict=True):
        t = item["turn"]
        text = raw[t][item["lo"] : item["hi"]]
        assert hide(text) == item["text"]
        entry["day" + k] = stated(scope, t, ref, text)
    return entry


def probes():
    base = {
        "scope": "s",
        "scopeA": "s",
        "scopeB": "s",
        "turnA": 1,
        "turnB": 1,
        "loA": 0,
        "hiA": 4,
        "lenA": 8,
        "loB": 4,
        "hiB": 8,
        "lenB": 8,
        "locked": False,
        "size": 2,
        "vote": 2,
        "slotA": 2,
        "slotB": 2,
        "distinctText": True,
        "withinTurn": True,
        "dayA": 5,
        "dayB": 10,
    }
    for delta in [
        {},
        {"loA": 4, "hiA": 8, "loB": 0, "hiB": 4},
        {"loB": 3},
        {"lenA": 9},
        {"hiA": 0},
        {"hiB": 9},
        {"scopeB": "x"},
        {"scope": ""},
        {"turnA": 0},
        {"distinctText": False},
        {"withinTurn": False},
        {"withinTurn": False, "turnA": 2},
        {"dayA": 0},
        {"dayA": 11},
        {"dayA": 10},
        {"dayB": 3652060},
    ]:
        yield base | delta
    for lock in (True, False):
        for a in range(4):
            for b in range(4):
                for v in range(4):
                    yield base | {"locked": lock, "slotA": a, "slotB": b, "vote": v}


def prepare(root, lab):
    rows = []
    selected = load(lab / "selected.json")
    for name, row in selected.items():
        scope = name.rsplit("-", 1)[0]
        raw = dict(load(root / "inputs" / (scope + ".json")))
        rows.extend(bind(scope, row, a, raw) for a in ARMS)
    assert len(rows) == 800
    rows.extend(probes())
    payload = json.dumps(rows)
    (lab / "typed.json").write_text(payload)
    result = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("JointMain.lean"))],
        input=payload + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    (lab / "lean.json").write_text(result.stdout)
    assert load(lab / "lean.json") == list(map(infer, rows))
    print(len(rows), flush=True)


def render(root, quant, axes, lab):
    rows = load(lab / "typed.json")
    outputs = load(lab / "cypher.json")
    assert outputs == load(lab / "lean.json") == list(map(infer, rows))
    selected = load(lab / "selected.json")
    packets = load(lab / "guarded/packets.json")
    source = load(quant / "frozen.json")
    extras = {
        r["name"]: {source[int(i)]["turn"] for i in r["source_ids"].split()}
        for r in csv_rows(quant / "exposure.csv")
    }
    old = {r["name"]: r for r in csv_rows(axes / "decisions.csv")}
    dest = {a: {} for a in ARMS[-2:]}
    trace = []
    for j, (name, row) in enumerate(selected.items()):
        p = packets[name]
        raw = dict(load(root / "inputs" / (name.rsplit("-", 1)[0] + ".json")))
        for i, arm in enumerate(ARMS):
            r = rows[4 * j + i]
            ready, gap = outputs[4 * j + i]
            a, b = r["turnA"], r["turnB"]
            opts, slot, _, _ = choose(row, arm)
            assert ready == bool(slot)
            text = p["evidence"]
            if arm in dest and ready:
                fragments = []
                for k in "AB":
                    t = r["turn" + k]
                    span = raw[t][r["lo" + k] : r["hi" + k]]
                    assert span in excerpt(text, t)
                    fragments.append(
                        f'T{t} "{span[:75]}{"…" if len(span) > 75 else ""}"'
                    )
                hint = (
                    "Possible events in question order: "
                    + " then ".join(fragments)
                    + ". "
                )
                hint += (
                    "Check dates and event identity."
                    if gap is None
                    else f"Candidate gap: {gap} days. Check both events."
                ) + "\n"
                protect = {
                    a,
                    b,
                    int(old[name]["start"]),
                    int(old[name]["end"]),
                } | extras[name]
                text = fit(text, hint, protect)
                assert all(
                    excerpt(text, t) == excerpt(p["evidence"], t) for t in protect if t
                )
            if arm in dest:
                dest[arm][name] = p | {"evidence": text}
            trace.append(
                {
                    "name": name,
                    "arm": arm,
                    "first": a,
                    "second": b,
                    "slot": slot,
                    "margin": opts[0]["score"]
                    - (opts[1]["score"] if len(opts) > 1 else 0)
                    if opts
                    else 0,
                    "pair": int(ready),
                    "same": int(ready and a == b),
                    "dates": sum(r["day" + k] > 0 for k in "AB"),
                    "gap": gap,
                    "changed": int(text != p["evidence"]),
                    "chars": len(text),
                    "packet": digest(text) if arm in dest else "",
                }
            )
    for arm, items in dest.items():
        (lab / arm).mkdir(exist_ok=True)
        (lab / arm / "packets.json").write_text(json.dumps(items))
    save(lab / "decisions.csv", trace)
    print(Counter((r["arm"], r["pair"], r["same"], r["dates"]) for r in trace))


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
