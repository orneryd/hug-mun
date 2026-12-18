"""Join selected clauses to stated days. Unresolved pairs cannot trigger a date lookup."""

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from endpoint_refs import clauses, features, mask, shortlist
from epoch_trial import LEAN, fit
from measure import save
from milestone import NEG, STAMP, propose
from reader import digest, load

ARMS = ("locked", "fallback")
PLAN = re.compile(
    r"\b(?:due|deadline|scheduled|target|plan\w*|expect\w*|will|intend\w*|want\w*|hope\w*)\b",
    re.IGNORECASE,
)


def stated(scope, turn, ref, text):
    if len(STAMP.findall(text)) != 1 or NEG.search(text) or "?" in text:
        return 0
    p = propose(scope, turn, text)
    if not p:
        return 0
    x = p["link"]
    shared = features(ref) & features(x["label"])
    if x["disputed"] or not shared or len(shared) * 2 < len(features(ref)):
        return 0
    if x["mode"] == "by":
        return (
            x["literal"]
            if re.search(r"\b(?:deadline|due)\b", ref, re.IGNORECASE)
            else 0
        )
    if x["mode"] != "on" or bool(PLAN.search(text)) != bool(PLAN.search(ref)):
        return 0
    return x["literal"]


def pick(r, k):
    count = r["size" + k]
    if r["lock" + k] and count:
        return 1
    v = r["vote" + k]
    return v if r["enabled"] and not r["lock" + k] and v <= count else 0


def infer(r):
    a, b = (pick(r, k) for k in "AB")
    ok = bool(
        a
        and b
        and r["slotA"] == a
        and r["slotB"] == b
        and r["scope"]
        and r["scopeA"] == r["scope"] == r["scopeB"]
        and r["turnA"] > 0
        and r["turnB"] > 0
        and r["turnA"] != r["turnB"]
    )
    i, j = r["dayA"], r["dayB"]
    return [ok, j - i if ok and 0 < i <= j <= 3652059 else None]


def bind(scope, pair, enabled, fetch):
    r = {"scope": scope, "enabled": enabled}
    for k, s in zip(
        "AB", pair or [{"choices": [], "locked": 0, "vote": 0}] * 2, strict=True
    ):
        r.update(
            {
                "scope" + k: scope,
                "size" + k: len(s["choices"]),
                "lock" + k: bool(s["locked"]),
                "vote" + k: s["vote"] if enabled else 0,
                "day" + k: 0,
            }
        )
        slot = pick(r, k)
        r["slot" + k] = slot
        r["turn" + k] = s["choices"][slot - 1]["turn"] if slot else 0
    if infer(r)[0]:
        for k, s in zip("AB", pair, strict=True):
            c = s["choices"][r["slot" + k] - 1]
            text = fetch(c["turn"], c["index"])
            assert mask(text) == c["text"]
            r["day" + k] = stated(scope, c["turn"], s["reference"], text)
    return r


def controls():
    for day in ("07", "03", None, "01", "02"):
        first = "I signed the rental agreement on 2024-03-02."
        last = (
            "I collected the garage keys" + (f" on 2024-03-{day}" if day else "") + "."
        )
        raw = {1: first, 2: "The truck was four days late.", 3: last}
        pair = [
            shortlist(x, [(t, 0, mask(s)) for t, s in raw.items()]) | {"vote": 0}
            for x in ("signed rental agreement", "collected garage keys")
        ]
        yield bind("demo", pair, False, lambda t, i, raw=raw: raw[t])


def probes():
    base = next(controls())
    for key, value in [
        ("scopeA", "other"),
        ("scope", ""),
        ("turnA", 3),
        ("turnB", 0),
        ("slotB", 2),
        ("dayA", 0),
        ("dayB", 3652060),
    ]:
        yield base | {key: value}
    for enabled in [True, False]:
        for lock in [True, False]:
            for slot in range(4):
                for vote in range(4):
                    yield base | {
                        "enabled": enabled,
                        "sizeA": 2,
                        "lockA": lock,
                        "slotA": slot,
                        "voteA": vote,
                    }


def prepare(root, lab):
    selected = load(lab / "selected.json")
    panels = load(lab / "guarded/packets.json")
    assert list(selected) == list(panels) and len(selected) == 200
    rows = []
    for name, pair in selected.items():
        scope = name.rsplit("-", 1)[0]

        def fetch(turn, i, scope=scope, p=panels[name]):
            raw = dict(load(root / "inputs" / (scope + ".json")))[turn]
            s = clauses(re.sub(r"\s*->->\s*[\d,]+\s*$", "", raw).strip())[i]
            assert s in excerpt(p["evidence"], turn)
            return s

        for arm in ARMS:
            rows.append(bind(scope, pair, arm == "fallback", fetch))
    rows.extend(controls())
    rows.extend(probes())
    check_lean(lab, rows)
    print(len(rows), list(map(infer, rows[400:405])))


def check_lean(lab, rows):
    raw = json.dumps(rows)
    (lab / "typed.json").write_text(raw)
    out = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("PairGateMain.lean"))],
        input=raw + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    (lab / "lean.json").write_text(out.stdout)
    assert load(lab / "lean.json") == list(map(infer, rows))


def render(prior, axes, lab):
    rows = load(lab / "typed.json")
    outputs = load(lab / "cypher.json")
    assert outputs == load(lab / "lean.json") == list(map(infer, rows))
    assert outputs[400:405] == [[True, i] for i in (5, 1, None, None, 0)]
    packets = load(lab / "guarded/packets.json")
    source = load(prior / "frozen.json")
    extras = {
        r["name"]: {source[int(i)]["turn"] for i in r["source_ids"].split()}
        for r in csv_rows(prior / "exposure.csv")
    }
    old = {r["name"]: r for r in csv_rows(axes / "decisions.csv")}
    dest = {a: {} for a in ARMS}
    decisions = []
    for j, (name, p) in enumerate(packets.items()):
        for i, arm in enumerate(ARMS):
            r = rows[2 * j + i]
            ready, gap = outputs[2 * j + i]
            a, b = r["turnA"], r["turnB"]
            hint = ""
            if ready:
                hint = f"Possible event pair, in question order: turns {a} and {b}. "
                hint += (
                    "Check the dates independently."
                    if gap is None
                    else f"Candidate elapsed days: {gap}. Verify event meanings."
                )
                hint += " A delay alone cannot measure the gap.\n"
            protect = {a, b, int(old[name]["start"]), int(old[name]["end"])} | extras[
                name
            ]
            text = fit(p["evidence"], hint, protect)
            assert all(
                excerpt(text, t) == excerpt(p["evidence"], t) for t in protect if t
            )
            dest[arm][name] = p | {"evidence": text}
            decisions.append(
                {
                    "name": name,
                    "arm": arm,
                    "first": a,
                    "second": b,
                    "pair": int(ready),
                    "dates": sum(r["day" + k] > 0 for k in "AB"),
                    "gap": gap,
                    "changed": int(text != p["evidence"]),
                    "chars": len(text),
                    "packet": digest(text),
                }
            )
    for arm in ARMS:
        (lab / arm).mkdir(exist_ok=True)
        (lab / arm / "packets.json").write_text(json.dumps(dest[arm]))
    save(lab / "decisions.csv", decisions)
    print(Counter((r["arm"], r["pair"], r["dates"], r["changed"]) for r in decisions))


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
