"""Delay one already visible field without adding another witness or another character."""

from agreement_routes import shortest
from clarification import apply
from clauses import csv_rows
from event_precision import evidence, verify
from measure import save
from neighbor_trial import proof
from precision_routes import feasible
from specialist_extract import fictional


def delayed(s, notes, out, tests):
    records, spec = fictional(notes / "temporal-agreement")
    anchors = spec["anchors"]
    by_id = {r["id"]: r for r in records}
    speakers = {r["source"]: i for i, r in enumerate(records, 1)}
    assert len(speakers) == len(records) == 20
    end = max([a[-1] for a in anchors] + [int(r["received"]) for r in records])
    roads = spec["minimum_minutes_undirected"]
    dist = shortest(roads)
    clocks = {
        r["id"]: int(r["minute"])
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    tags = {
        (r["report"], r["cut"]): r["pattern"]
        for r in csv_rows(out / "sightings.csv")
        if r["arm"] == "fresh"
    }
    checks, decisions, results = [], [], []
    for r in csv_rows(out / "routes.csv"):
        if r["arm"] != "range":
            continue
        rid, label = r["report"], r["cut"]
        record = by_id[rid]
        start = int(record["received"])
        cut = start if label == "arrival" else end
        full = tags[rid, label]
        assert full == tags[rid, "arrival"]
        minute = clocks[rid]
        direct = bool(int(r["direct"]))
        e = evidence(direct, True, int(r["time"]), int(r["precision"]), minute >= 0)
        site = r["site"]
        sites = {site} if site else set()
        if r["precision"] == "1":
            sites.update(y if x == site else x for x, y, _ in roads if site in (x, y))
        assert len(sites) == int(r["sites"])
        indexes = [i for i, c in enumerate(full) if c != "?" and direct]
        for arm in ("unsplit", "ignore", "clarify"):
            fields = list(full)
            if indexes and arm != "unsplit":
                i = indexes[-1]
                speaker = speakers[record["source"]]
                patch = {
                    "owner": speaker,
                    "author": speaker,
                    "key": i + 1,
                    "target": i + 1,
                    "version": 1,
                    "parent": 1,
                    "prior": start,
                    "received": start + 1,
                    "cutoff": cut,
                    "direct": direct,
                    "unique": True,
                    "correction": False,
                    "old": 0,
                    "detail": ord(full[i]),
                }
                fields[i] = "?"
                if arm == "clarify":
                    tests.append(patch)
                    _, val, _ = apply(patch)
                    if val:
                        fields[i] = chr(val)
            pattern = "".join(fields)
            ids = feasible(
                {"e": e, "minute": minute, "received": start, "pattern": pattern},
                anchors,
                dist,
                cut,
                sites,
                int(r["tolerance"]),
                checks,
            )
            reason = (
                "unknown"
                if ids is None
                else "conflict"
                if not ids
                else "ambiguous"
                if len(ids) > 1
                else "accepted"
            )
            answer = ids[0] if reason == "accepted" else 0
            if arm == "unsplit":
                assert (str(answer), reason, ids or []) == (
                    r["answer"],
                    r["reason"],
                    list(map(int, r["options"].split())),
                )
            results.append(
                {
                    "report": rid,
                    "cut": label,
                    "arm": arm,
                    "split": int(bool(indexes)),
                    "reason": reason,
                    "answer": answer,
                }
            )
            decisions.append([ids is None, ids or []])
    verify(checks)
    assert len(results) == 120 and proof("ReportChoice", decisions) == [
        r["answer"] for r in results
    ]
    save(out / "delayed.csv", results)
