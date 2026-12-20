"""Post-score evidence audit. No access to this module during selection."""

import sys
from collections import defaultdict
from pathlib import Path

from identity_slots_dates import verify
from measure import save
from reader import load
from repeat import encode, unpack
from role_match_score import records
from sequence_score import chronology
from source_inventory import arrangement


def run(s, notes, out):
    verify(notes, out, "seal.csv", "path-admission/reopen")
    results = []
    last = None
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            data = load(out / "pack" / (scope + ".json"))
            last = scope
        prior, direct, new = (data[name][m] for m in ("prior", "direct", "Pair"))
        a, b = (set(map(tuple, page["rows"])) for page in (prior, new))
        pool = {r[0] for page in (prior, direct) for r in page["rows"]}
        visible = {tuple(r) for page in (prior, direct) for r in page["rows"]}
        cited = {option[0] for group in groups for option in group if len(option) == 1}

        def hits(rows, cited=cited, bank=bank, groups=groups, ref=ref):
            view = defaultdict(list)
            for k, j, l, h in rows:
                if k in cited:
                    view[k].append((l, h, bank[k][j][2][l:h]))
            return chronology(groups, ref, view)[0]

        counts = {
            m: hits(rows)
            for m, rows in (
                ("prior", a),
                ("second", b),
                ("common", a & b),
                ("union", a | b),
            )
        }
        assert (
            counts["common"] <= min(counts["prior"], counts["second"])
            and max(counts["prior"], counts["second"]) <= counts["union"]
        )
        row = {"name": name, "n": len(ref), **counts}
        for label, base, other, page in (("prior", a, b, prior), ("second", b, a, new)):
            spare = 32000 - unpack(bank, page)[0]
            row[label + "_spare"] = spare
            row[label + "_cost"] = -1
            if counts[label] < len(ref) == counts["union"]:
                found = []
                for r in sorted(other - base):
                    if r[0] not in cited or hits(base | {r}) != len(ref):
                        continue
                    # Keep only one copy of a given source statement.
                    if any(x[:2] == r[:2] for x in base):
                        continue
                    whole = arrangement([list(x) for x in sorted(base | {r})])
                    if page["mode"] == "repeat":
                        cost = len(encode(bank, whole, set(page["new"]))[0]) - (
                            32000 - spare
                        )
                    else:
                        assert page["mode"] == "lines"
                        cost = r[3] - r[2] + 1
                    found.append(
                        (cost, r[0] in pool, r in visible, r[0] in {x[0] for x in base})
                    )
                if found:
                    cost, inpool, seen, same = min(found)
                    row[label + "_cost"] = cost
                    row[label + "_reached"] = int(inpool)
                    row[label + "_visible"] = int(seen)
                    row[label + "_retained_report"] = int(same)
            for k in ("reached", "visible", "retained_report"):
                row.setdefault(label + "_" + k, -1)
        results.append(row)
    assert len(results) == 200
    save(out / "changes.csv", results)
    for key in ("common", "prior", "second", "union"):
        print(key, sum(r[key] for r in results), sum(r[key] == r["n"] for r in results))
    for r in results:
        if r["union"] == r["n"] and min(r["prior"], r["second"]) < r["n"]:
            print(r)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
