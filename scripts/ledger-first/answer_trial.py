"""Build predictions without consulting source mappings, elapsed-time rubrics or track truth."""

import sys
from pathlib import Path

from answer_dispatch import run as dispatch
from answer_gate import pool, verify
from answer_passages import fact, ledger, request
from clauses import csv_rows
from endpoint_refs import fragments
from hint_panel import ARMS
from measure import save, sha
from reader import load


def stage(q):
    lead = q["lead"]
    if not lead:
        return "no_lead"
    f = next(x for x in q["facts"] if x["id"] == lead)
    if not f["grounded"] or f["scope"] != q["scope"]:
        return "source"
    if not f["checked"]:
        return "no_role"
    if f["role"] != q["role"] or not q["role"]:
        return "wrong_role"
    if not f["matched"]:
        return "identity"
    if len(pool(q)) != 1:
        return "ambiguous"
    return "full" if f["value"] else "partial"


def run(
    base, sn, prev, gn, lab, *, projections=None, route=dispatch, compile_endpoint=None
):
    out = lab / "output"
    for r in csv_rows(sn / "full/manifest.csv"):
        assert sha(base / r["file"]) == r["sha256"]
    records = {r["uid"]: r for r in load(base / "records.json")}
    packets = load(prev / "split/packets.json")
    plans = load(base / "plans.json")
    selected = load(base / "selected.json")
    assert len(selected) == len(plans) == 200
    scope_ids = {
        s: i for i, s in enumerate(sorted({r["scope"] for r in records.values()}), 1)
    }
    rows = []
    if projections is None:
        projections = {name: (records, None) for name in ("stored", "explicit")}
    for method, (inputs, approved) in projections.items():
        assert inputs.keys() == records.keys()
        claims = ledger(inputs, lab, method, approved=approved)
        trials = []
        group = []
        for row in selected:
            name = row["name"]
            packet = packets[name]
            scope = name.rsplit("-", 1)[0]
            sid = scope_ids.get(scope, 0)
            parts = fragments(packet["question"]) or ("", "")
            queries = []
            for ids, ref in zip(plans[name]["ids"], parts, strict=True):
                assert len(ids) == len(set(ids))
                if compile_endpoint is not None:
                    queries.append(
                        compile_endpoint(
                            method,
                            name,
                            len(queries),
                            ids,
                            ref,
                            scope,
                            sid,
                            packet,
                            claims,
                        )
                    )
                    continue
                facts = [fact(inputs[u], scope, sid, ref, packet, claims) for u in ids]
                queries.append({"scope": sid, "role": request(ref), "facts": facts})
            for arm in ARMS:
                left, right = [
                    q | {"lead": x["uid"]}
                    for q, x in zip(queries, row[arm], strict=True)
                ]
                trials.append({"left": left, "right": right})
                item = {"name": name, "method": method, "arm": arm}
                for side, q in zip("AB", (left, right), strict=True):
                    item["lead" + side] = q["lead"]
                    item["role" + side] = q["role"]
                    item["eligible" + side] = len(pool(q))
                    item["stage" + side] = stage(q)
                group.append(item)
        for r, (a, b, v) in zip(group, verify(trials), strict=True):
            assert bool(a) == (r["stageA"] in ("full", "partial"))
            assert bool(b) == (r["stageB"] in ("full", "partial"))
            rows.append(r | {"idA": a, "idB": b, "elapsed": v - 1 if v else ""})
    save(out / "decisions.csv", rows)
    route(gn, base, out)
    save(
        out / "frozen.csv",
        [{"file": k, "sha256": sha(out / k)} for k in ("decisions.csv", "routes.csv")],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
