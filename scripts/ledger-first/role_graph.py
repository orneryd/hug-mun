"""Project candidate date roles through both Lean gates and read actual NornicDB edges."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import NOTES, csv_rows
from clock_graph import verify
from dual_graph import gate
from measure import save
from reader import digest, load
from role_votes import audit, key

ARMS = ("occ", "typed", "checked", "single_occ", "single_typed", "isolated")


def reference(e, starts, guarded):
    if not e["bound"] or (guarded and (not e["near"] or e["foreign"])):
        return ""
    label = e["label"]
    if e["correction"]:
        return "occurrence" if label == "C" else ""
    if label == "O" and not (guarded and e["onset"]):
        return "occurrence"
    if label == "S" and starts and (not guarded or e["onset"]):
        return "start"
    return ""


def request(r, features, label, arm, tracks):
    starts = arm not in ("occ", "single_occ")
    guarded = arm in ("checked", "isolated")
    e = {k: features[k] for k in ("bound", "near", "foreign", "onset")}
    e.update(label=label, correction=r["correction"])
    field = reference(e, starts, guarded)
    history = tracks[r["topic"], field]
    prior = [x for x in history if x["day"] == r["day"]]
    old = prior[-1]["id"] if r["correction"] and prior else ""
    return {
        "evidence": e,
        "starts": starts,
        "guarded": guarded,
        "item": dict(r, field=field, revises=old),
        "history": history,
    }


def project(rows, codes, labels, arm, apply):
    tracks = defaultdict(list)
    claims = []
    reasons = {}
    for r in rows:
        k = key(r)
        q = request(r, codes[k], labels[k], arm, tracks)
        field, ok = apply([q])[0]
        item = q["item"]
        assert field == item["field"]
        reasons[r["id"]] = field if ok else ("clock" if field else "role")
        if ok:
            tracks[r["topic"], field].append(item)
            claims.append(item)
    return claims, reasons


def build(work, out):
    codes, batch, solo, _ = audit(work, out)
    folder = work / "graphs"
    folder.mkdir(exist_ok=True)
    graphs = []
    links = []
    reason_rows = []
    summary = []
    seen = defaultdict(set)
    with gate("roles") as roles, gate("clocks") as clocks:
        for path in sorted((work / "previous" / "dates").glob("*.json")):
            scope = path.stem
            candidates = load(path)["rows"]
            projection = {}
            decisions = {r["id"]: {"digest": digest(key(r))} for r in candidates}
            for arm in ARMS:
                single = arm in ("single_occ", "single_typed", "isolated")
                rows = candidates
                claims, reasons = project(
                    rows, codes, solo if single else batch, arm, roles
                )
                for pos, row in decisions.items():
                    row[arm] = reasons[pos]
                arcs, report, answers = verify(
                    scope, claims, clocks, work / "dualprobe"
                )
                fields = {r["id"]: r["field"] for r in claims}
                projection[arm] = {"arcs": arcs, "report": report}
                for rel, a, b in arcs:
                    assert fields[a] == fields[b]
                    h = digest([scope, a, b])
                    links.append(
                        {"arm": arm, "id": h, "field": fields[a], "relation": rel}
                    )
                    seen[arm].add(h)
                counts = Counter(reasons.values())
                graphs.append(
                    {
                        "arm": arm,
                        "scope": scope,
                        "inputs": len(rows),
                        "rejected": counts["role"],
                        "conflicts": counts["clock"],
                        "occurrences": counts["occurrence"],
                        "starts": counts["start"],
                        "reads": len(answers),
                        "precedes": sum(k == "PRECEDES" for k, _, _ in arcs),
                        "revisions": sum(k == "SUPERSEDES" for k, _, _ in arcs),
                        "graph": digest(projection[arm]),
                    }
                )
            reason_rows.extend(decisions.values())
            (folder / path.name).write_text(json.dumps(projection))
    assert len(graphs) == 100 * len(ARMS) and len(reason_rows) == 1311
    prior = csv_rows(NOTES / "two-clocks" / "links.csv")
    review = csv_rows(NOTES / "two-clocks" / "review.csv")
    for arm in ARMS:
        counts = Counter()
        for row in graphs:
            if row["arm"] == arm:
                counts.update({k: v for k, v in row.items() if type(v) is int})
        assert counts["inputs"] == sum(
            counts[x] for x in ["rejected", "conflicts", "occurrences", "starts"]
        )
        assert counts["precedes"] + counts["revisions"] == len(seen[arm])
        matched = {r["id"] for r in prior if r["kind"] == "wide"} & seen[arm]
        summary.append(
            dict(
                arm=arm,
                **counts,
                wide_retained=len(matched),
                new=len(seen[arm] - matched),
            )
        )
        for case in review:
            case[arm] = any(h.startswith(case["id_prefix"]) for h in seen[arm])
    save(out / "decisions.csv", reason_rows)
    save(out / "graphs.csv", graphs)
    save(out / "inventory.csv", summary)
    save(out / "reviewed-links.csv", review)
    if links:
        save(out / "links.csv", links)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
