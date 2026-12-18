"""Convert the frozen ingestion output to typed checks and visible evidence."""

import json
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import date
from itertools import product
from pathlib import Path

from axes_ingest import PROMPTS, proposals
from clauses import csv_rows
from epoch_bridge import clean, scheduled
from epoch_trial import LEAN, fit
from measure import save
from reader import digest, load


def typed(row, codes, prior, schedule):
    s = clean(row | {"role": codes["timing"]})
    if schedule:
        # A separately recognized forecast can never write an actual state.
        s.update(clean=True, same=True, direct=True)
    return {
        "span": s,
        "previous": prior,
        "priorScope": s["scope"],
        "schedule": schedule,
        "identity": codes["identity"],
        "status": codes["status"],
    }


def grid():
    for kind in ("direct", "handoff", "gap", "schedule"):
        for identity, status, timing in product(*(v[0] for v in PROMPTS.values())):
            direct = kind in ("direct", "schedule")
            row = {
                "scope": kind,
                "turn": 2,
                "day": 500,
                "amount": 2,
                "factor": 7,
                "same": True,
                "clean": True,
                "direct": direct,
                "ended": not direct,
                "immediate": kind == "handoff",
            }
            yield typed(
                row,
                {"identity": identity, "status": status, "timing": timing},
                2 if direct else 1,
                kind == "schedule",
            )


def run_gate(dest, rows):
    dest.mkdir(exist_ok=True)
    raw = json.dumps(rows)
    (dest / "typed.json").write_text(raw)
    out = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("AxesMain.lean"))],
        input=raw + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    (dest / "axes-lean.json").write_text(out.stdout)


def prepare(base, lab):
    requests = []
    rows = load(lab / "axes.json")
    scope = None
    for item, (group, row, e) in zip(rows, proposals(base), strict=True):
        assert (
            group == item["group"]
            and digest(row.pop("data")) == item["input"]
            and row == item["row"]
        )
        assert item["prior"] == (e["priorTurn"] if e else row["turn"])
        assert len(set(item["keys"].values())) == 3
        for axis, key in item["keys"].items():
            assert load(lab / "axis-cache" / (key + ".json")) == {
                "key": key,
                "role": item["codes"][axis],
            }
        schedule = False
        if group == "beamSingle":
            if scope != row["scope"]:
                scope = row["scope"]
                messages = dict(load(base / "inputs" / (scope + ".json")))
            schedule = scheduled(row | {"role": "S"}, messages[row["turn"]])
        requests.append(typed(row, item["codes"], item["prior"], schedule))
    assert len(requests) == 139
    run_gate(lab, requests + list(grid()))


def perturb(lab):
    original = load(lab / "typed.json")
    items = []
    for r in load(lab / "sensitivity.json"):
        old = original[r["index"]]
        for variant in ("reverse", "recode"):
            items.append(old | {"span": old["span"] | {"role": r[variant]}})
    assert len(items) == 92
    run_gate(lab / "sensitivity", items)


def decisions(lab):
    lean = load(lab / "axes-lean.json")
    cypher = load(lab / "axes-cypher.json")
    assert len(lean) == len(cypher) == len(load(lab / "typed.json"))
    for i, (a, b) in enumerate(zip(lean, cypher, strict=True)):
        assert a == b and None in a, (i, a, b)
    return cypher


def excerpt(text, t):
    mark = f"[Turn {t}] "
    return text.split(mark, 1)[1].split("[Turn ", 1)[0] if text.count(mark) == 1 else ""


def hint(item, out):
    x = item["row"]
    c = item["codes"]
    identity = {
        "S": "same subject?",
        "D": "different subjects?",
        "U": "identity unclear",
    }[c["identity"]]
    status = {
        "P": "plan",
        "A": "reported activity",
        "R": "offset or rate",
        "U": "status unclear",
    }[c["status"]]
    if out[0]:
        timing = "inferred exclusive end " + str(date.fromordinal(out[0]))
    elif out[1]:
        timing = "projected exclusive end " + str(date.fromordinal(out[1]))
    else:
        timing = {"G": "possible gap", "E": "possible end or deadline"}.get(
            c["timing"], "start unverified"
        )
    ref = (
        str(x["turn"]) if item["prior"] == x["turn"] else f"{item['prior']}/{x['turn']}"
    )
    return f"Tentative {ref} ({x['span']}): {identity}, {status}, {timing}.\n"


def render(prior, lab):
    results = decisions(lab)
    rows = load(lab / "axes.json")
    assert len(results) == 379
    assert sum(a is not None for a, b in results[139:]) == 2
    assert sum(b is not None for a, b in results[139:]) == 2
    indexed = defaultdict(list)
    for r, out in zip(rows, results[:139], strict=True):
        if r["group"].startswith("beam"):
            indexed[r["row"]["scope"]].append((r, out))
    for name in ("epoch", "axes"):
        (lab / name).mkdir(exist_ok=True)
    shutil.copyfile(prior / "epoch/packets.json", lab / "epoch/packets.json")
    packets = load(lab / "epoch/packets.json")
    traces = []
    for old in csv_rows(prior / "decisions.csv"):
        name = old["name"]
        p = packets[name]
        before = p["evidence"]
        assert digest(before) == old["packet"]
        protected = {int(old[k]) for k in ("start", "end")}
        header = ""
        visible = 0
        for item, out in indexed[name.rsplit("-", 1)[0]]:
            row = item["row"]
            t = row["turn"]
            earlier = item["prior"]
            if row["literal"] in excerpt(before, earlier) and row["span"] in excerpt(
                before, t
            ):
                protected.update([t, earlier])
                header += hint(item, out)
                visible += 1
        after = fit(before, header, protected)
        assert len(after) <= 16000 and all(f"[Turn {t}] " in after for t in p["ids"])
        assert all(excerpt(before, t) == excerpt(after, t) for t in protected if t)
        p["evidence"] = after
        traces.append(
            old
            | {
                "visible": visible,
                "shown": visible if after != before else 0,
                "changed": int(after != before),
                "chars": len(after),
                "packet": digest(after),
            }
        )
    assert len(traces) == len(packets) == 200
    save(lab / "decisions.csv", traces)
    (lab / "axes/packets.json").write_text(json.dumps(packets))
    print("exposed", sum(r["changed"] for r in traces), sum(r["shown"] for r in traces))


if __name__ == "__main__":
    {"prepare": prepare, "perturb": perturb, "render": render}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
