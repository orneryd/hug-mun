"""Swap disjoint fields on identical fictional reports. Do not join vehicle identities."""

import sys
from pathlib import Path

from clauses import csv_rows
from group_dispatch import job, run, unpack
from hint_panel import read_codes
from leads_luna import identity
from measure import save
from neighbor_trial import proof
from specialist_extract import POLICE, bundle, dispatch_jobs, fictional
from specialist_join import allowed, key


def dispatch(gn, jn, lab):
    codes = read_codes(lab / "passes.csv")
    old = read_codes(jn / "literal/predictions/dispatch.csv")
    reports, spec = fictional(gn)
    places = spec["places"]
    jobs = [job(r, places, True) for r in reports]
    assert len({r["id"] for r in reports}) == len(reports) == len(old) == 20
    source = {s: i for i, s in enumerate(sorted(r["id"] for r in reports), 1)}

    def stamp(r):
        return key(source[r["id"]], int(r["received"]) + 1, 1)

    predictions = {}
    for r in reports:
        for kind, data in bundle(dispatch_jobs(r, places), codes).items():
            if data:
                predictions[kind, r["id"]] = stamp(r), data
    links, fields = [], []
    for mode in ("identity", "activity", "time", "full"):
        folder = lab / "police" / mode
        (folder / "output").mkdir(parents=True, exist_ok=True)
        if not (folder / "ledgerprobe").exists():
            (folder / "ledgerprobe").symlink_to(lab / "ledgerprobe")
        rows = []
        tests = []
        for r, req in zip(reports, jobs, strict=True):
            h = identity(req)
            data = unpack(req, old[h])
            t = {"key": stamp(r)}
            for name, kind in (
                ("identities", "identity"),
                ("activities", "activity"),
                ("times", "time"),
            ):
                if mode in (kind, "full"):
                    k, updates = predictions[kind, r["id"]]
                    assert set(updates) == set(POLICE[kind][0])
                    data.update(updates)
                else:
                    k = stamp(r)
                t[name] = [k]
            if not allowed(t):
                raise ValueError("incompatible report keys")
            tests.append(t)
            props = req["text"]["format"]["schema"]["properties"]
            rows.append({"request": h, "code": "|".join(str(data[x]) for x in props)})
        save(folder / "dispatch.csv", rows)
        run("replay", gn, folder, True)
        out = folder / "output"
        records = csv_rows(out / "clock.csv")
        checks = []
        for t, x, r in zip(tests, records, reports, strict=True):
            assert x["id"] == r["id"] and int(x["receipt"]) == int(r["received"])
            c = {
                "estimate": int(x["proposed"]) + 1,
                "supported": int(x["supported"]) + 1,
                "receipt": int(x["receipt"]) + 1,
                "cited": bool(
                    x["activity"] and x["cue"] and x["reported_receipt"] == x["receipt"]
                ),
            }
            checks.append({"trial": t, "clock": c})
        assert proof("PassJoin", checks) == [int(x["checked"]) + 1 for x in records]
        for dataset, filename in [
            (links, "dispatch-links"),
            (fields, "dispatch-fields"),
        ]:
            dataset.extend(
                dict(swap=mode, **x)
                for x in csv_rows(out / (filename + ".csv"))
                if "previous" not in x.values()
            )
    save(lab / "output/swaps.csv", links)
    save(lab / "output/fields-police.csv", fields)


if __name__ == "__main__":
    dispatch(*map(Path, sys.argv[1:]))
