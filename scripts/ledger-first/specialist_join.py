"""Reconcile sibling outputs by local action position. No slot-order fallback."""

import sys
from pathlib import Path

from group_dates import groups
from group_panel import run
from group_words import locate
from hint_panel import read_codes
from leads_luna import identity
from measure import save
from neighbor_trial import proof
from role_extract import task
from role_rules import decode
from specialist_extract import FIELDS, bundle, parts


def key(source, mark, anchor):
    return {"source": source, "mark": mark, "anchor": anchor}


def allowed(t):
    k = t["key"]
    return min(k.values()) > 0 and all(
        t[n].count(k) == 1 for n in ("identities", "activities", "times")
    )


def reconcile(source, j, fields, words, indices):
    def slot(kind, suffix):
        def get(k):
            v = fields[kind].get(f"D{j}_{k}{suffix}")
            if k == "status":
                return v or 0
            return locate(words, indices, v)

        return {k: get(k) for k in FIELDS[kind]}

    sets = {k: [slot(k, s) for s in ("", "2")] for k in FIELDS}
    pool = {
        name: [key(source, j, item["action"]) for item in sets[k]]
        for name, k in (
            ("identities", "identity"),
            ("activities", "activity"),
            ("times", "time"),
        )
    }
    for i, x in enumerate(sets["time"]):
        trial = dict(key=pool["times"][i], **pool)
        joined = allowed(trial)
        result = {}
        if joined and x["status"]:
            for slots in sets.values():
                result.update(next(r for r in slots if r["action"] == x["action"]))
        yield trial, joined, result, x


def assemble(args, lab):
    codes = read_codes(lab / "passes.csv")
    old = read_codes(args[-1] / "predictions/fields.csv")
    full, multi, tests, audit = [], [], [], []
    for gid, group in enumerate(groups(*args), 1):
        jobs, shifts, words, original = parts(group)
        fields = bundle(jobs, codes)
        for j, ((_, r), shift) in enumerate(zip(group, shifts, strict=True), 1):
            req = task(r[3])
            h = identity(req)
            mapped = {}
            for i, (trial, joined, result, x) in enumerate(
                reconcile(gid, j, fields, words, original[f"D{j}_action"]["enum"]), 1
            ):
                tests.append(trial)
                audit.append(
                    {
                        "group": gid,
                        "size": len(group),
                        "mark": j,
                        "slot": i,
                        "panel": r[0] if r[-1] else "beam",
                        "complete": int(all(fields.values())),
                        "status": x["status"],
                        "anchor": x["action"],
                        "joined": int(joined),
                        "actor": result.get("actor", 0),
                        "event": result.get("event", 0),
                    }
                )
                for name, value in result.items():
                    mapped[name + ("2" if i == 2 else "")] = (
                        value + shift if name != "status" and value else value
                    )
            code = "|".join(
                str(mapped.get(k, 0))
                for k in req["text"]["format"]["schema"]["properties"]
            )
            decode(req, code)
            full.append({"request": h, "code": code})
            multi.append({"request": h, "code": old[h] if len(group) == 1 else code})
    assert len(full) == 2593
    assert proof("PassJoin", tests) == [bool(x["joined"]) for x in audit]
    save(lab / "joins.csv", audit)
    save(lab / "fields.csv", full)
    save(lab / "multi/fields.csv", multi)


def select(mode, args, hints, att, prev, jn, lab):
    extra = [jn / k / "predictions/changes.csv" for k in ("numbered", "literal")]
    for path in (lab, lab / "multi"):
        run(mode, *args, hints, att, prev, path, extra=extra, meter=lab)
        extra.append(path / "changes.csv")


if __name__ == "__main__":
    *args, hints, att, prev, jn, lab = map(Path, sys.argv[2:])
    assemble(args, lab)
    select(sys.argv[1], args, hints, att, prev, jn, lab)
