"""Rebuild a source-only claim index, then bind questions to the same fixed contexts."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from endpoint_refs import fragments
from independent_gate import accepts, evaluate, follow, ledger, resolve
from measure import save, sha
from neighbor_trial import proof
from parallel_search import passage
from parallel_trial import graph
from reader import digest, load
from reconstruct_luna import ROLES, identity, inputs, packet
from reconstruct_rules import claim, isolate, judge, states, verify

ARMS = ("baseline", "proposal", "checked")


def ingest(s, notes, lab, amended=False):
    n = notes / "temporal-reconstruction"
    items = csv_rows(n / "proposals.csv")
    requests = {r["request"]: r for r in items}
    assert len(requests) == len(items) == 2010
    used = set()
    checks = []
    rows = []
    police = {}
    sample = []
    additions = defaultdict(list)
    scope = None
    for uid, (key, ws) in enumerate(inputs(s, notes), 1):
        h = identity(packet(ws))
        r = requests[h]
        used.add(h)
        assert r["tokens"] == digest(ws) and r["panel"] == key[0]
        code = json.loads(r["code"])
        assert len(code) in (0, 2)
        for values in code:
            assert len(values) == 7 and all(type(x) is int for x in values)
            assert 0 <= values[0] < len(ROLES) and values[1] in (0, 1)
            assert all(
                0 <= x <= len(ws) and (not x or ws[x - 1] not in ("TARGET", "OTHER"))
                for x in values[2:]
            )
        beam = key[0] == "beam"
        fiction = key[0] == "fiction"
        year = key[-1] if beam else 0
        stage = {"proposal": False, "checked": False}
        if amended:
            ws, code = isolate(ws, code)
        for c, valid in judge(ws, code, year, fiction):
            checks.append(c)
            accepted, observed, dated = states(c)
            action = ws[c["action"] - 1] if c["action"] else ""
            slot = c["key"]
            rows.append(
                {
                    "uid": uid,
                    "panel": key[0],
                    "slot": slot,
                    "role": c["role"],
                    "owner": c["owner"],
                    "actor": c["actor"],
                    "action": c["action"],
                    "alias": c["aliasHint"],
                    "grounded": int(c["grounded"]),
                    "direct": int(c["direct"]),
                    "safe": int(c["safe"]),
                    "relay": int(c["relay"]),
                    "proposed": int(valid),
                    "retained": int(accepted),
                    "observed": int(observed),
                    "dated": int(dated),
                }
            )
            stage["proposal"] |= bool(valid and c["role"] == 1)
            stage["checked"] |= observed
            if not beam or not valid:
                continue
            if scope != key[1]:
                scope = key[1]
                raw = dict(
                    load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json"))
                )
            fact = claim(key, ws, c, passage(raw[key[2]])) | {"uid": uid, "slot": slot}
            additions[scope, key[2], "proposal"].append(fact)
            if accepted:
                additions[scope, key[2], "checked"].append(fact)
            if observed:
                sample.append(
                    {
                        "uid": uid,
                        "slot": slot,
                        "action": action,
                        "actor": ws[c["actor"] - 1],
                        "text": " ".join(ws),
                    }
                )
        if fiction:
            police[key[1]] = (key[2], stage)
    assert used == requests.keys() and len(police) == 20
    verify(checks)
    save(lab / "output/claims.csv", rows)
    save(
        lab / "sample.csv",
        [sample[i * len(sample) // 20] for i in range(20)]
        if len(sample) >= 20
        else sample,
    )
    return additions, police


def reports(s, notes, lab, police, amended=False):
    # Hold all vehicle evidence fixed. Additional claim support can only veto.
    times = {
        r["id"]: int(r["minute"])
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    decisions = []
    for r in csv_rows(notes / "temporal-parallel/results/vehicles.csv"):
        if r["arm"] != "parallel":
            continue
        report = r["report"]
        minute, valid = police[report]
        for arm in ARMS:
            support = arm == "baseline" or (
                minute >= 0 and minute == times[report] and valid[arm]
            )
            row = r | {"arm": arm, "support": int(support)}
            if r["answer"] and not support and not (amended and arm == "checked"):
                row.update(answer="", reason="unsupported")
            decisions.append(row)
    assert len(decisions) == 120
    save(lab / "output/vehicles.csv", decisions)


def run(s, notes, lab, amended=False):
    out = lab / "output"
    prev = notes / "temporal-parallel/results"
    for r in csv_rows(prev / "frozen.csv"):
        assert sha(prev / r["file"]) == r["sha256"]
    additions, police = ingest(s, notes, lab, amended)
    reports(s, notes, lab, police, amended)
    fields = s / "temporal-fields-v1"
    inventory = {x["scope"]: x for x in csv_rows(fields / "inventory.csv")}
    packets = load(s / "temporal-independent-v1/split/packets.json")
    old = {
        r["name"]: r
        for r in csv_rows(prev / "predictions.csv")
        if r["arm"] == "parallel"
    }
    scope = None
    panels = []
    visible_days = []
    for r in csv_rows(prev / "retrieval.csv"):
        if r["arm"] != "parallel":
            continue
        name = r["name"]
        key = name.rsplit("-", 1)[0]
        if key != scope:
            scope = key
            source = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
            store = fields / "store" / source.name
            assert (
                sha(source) == inventory[key]["input_sha"]
                and sha(store) == inventory[key]["store_sha"]
            )
            raw = dict(load(source))
            index, _ = ledger(key, raw, load(store), True)
        turns = list(map(int, r["turns"].split()))
        visible = {i: passage(raw[i]) for i in turns}
        assert digest(list(visible.values())) == r["context"]
        assert (
            len(turns) <= 24
            and sum(len(f"[Turn {t}] {v}\n") for t, v in visible.items())
            == int(r["chars"])
            <= 16000
        )
        for arm in ARMS:
            local = {}
            for i, text in visible.items():
                prior = [x for x in index[i] if x["quote"] in text]
                added = additions[key, i, arm]
                assert all(x["quote"] in text for x in added)
                local[i] = prior + added
                for x in local[i]:
                    visible_days.append(
                        {
                            "name": name,
                            "arm": arm,
                            "turn": i,
                            "uid": x.get("uid", 0),
                            "slot": x.get("slot", 0),
                            "year": x["year"],
                            "month": x["month"],
                            "day": x["day"],
                            "observed": int(x["occurred"]),
                            "full": int(x["ordinal"] > 0),
                        }
                    )
            panels.append((r | {"arm": arm}, turns, local))
    chains = graph(lab, lab, panels)
    cases = []
    pred = []
    saved = {}
    for panel, (r, turns, local) in enumerate(panels, 1):
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        refs = fragments(packets[name]["question"])
        row = {
            "name": name,
            "arm": r["arm"],
            "a": 0,
            "b": 0,
            "a_uid": 0,
            "b_uid": 0,
            "days": "",
        }
        if refs:
            (a, left), (b, right) = [
                resolve(scope, ref, turns, local, True) for ref in refs
            ]
            if r["arm"] == "baseline":
                saved[name] = ((a, left), (b, right))
            if amended and r["arm"] == "checked":
                (a, left), (b, right) = [
                    prior_pair if accepts(prior_pair[0]) else new
                    for prior_pair, new in zip(
                        saved[name], ((a, left), (b, right)), strict=True
                    )
                ]
            path = follow(a, b, chains[panel])
            checked = evaluate(a, b, path)
            cases.append({"a": a, "b": b, "path": path})
            for side, ok, candidate in zip(
                "ab", checked[:2], (left, right), strict=True
            ):
                if ok:
                    row[side] = candidate["turn"]
                    row[side + "_uid"] = candidate.get("uid", 0)
            row["days"] = checked[-1] or ""
        if r["arm"] == "baseline":
            assert all(str(row[k]) == old[name][k] for k in ("a", "b", "days"))
        pred.append(row)
    assert len(cases) == 498 and proof("Endpoints", cases) == [
        evaluate(**x) for x in cases
    ]
    print(len(cases), "interval checks matched", flush=True)
    save(out / "predictions.csv", pred)
    # Restrict this occurrence inventory to private scratch. Freeze before labels.
    save(lab / "visible.csv", visible_days)
    save(
        out / "frozen.csv",
        [
            {"file": k, "sha256": sha((lab if k == "visible.csv" else out) / k)}
            for k in ("claims.csv", "vehicles.csv", "predictions.csv", "visible.csv")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), amended=sys.argv[4:] == ["--isolated"])
