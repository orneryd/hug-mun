"""Only frozen decisions are joined to BEAM and fictional reference keys."""

import sys
from collections import Counter
from pathlib import Path

from answer_score import score
from attach_score import compatible, reference
from clauses import csv_rows
from group_compare import keyed
from measure import save
from reader import load
from resolve_audit import labels
from speech_calendar import audit


def evaluate(b, gn, base, out, *, evidence=None, added_plans=()):
    score(b, gn, base, out)
    audit(b, base, out)
    rows = keyed(out / "decisions.csv", "name", "method", "arm")
    evidence = evidence or out
    requests = keyed(evidence / "requests.csv", "name", "side")
    claims = keyed(evidence / "links.csv", "uid")
    for uid in added_plans:
        assert (uid,) not in claims
        claims[uid,] = {"role": "4"}
    rec = {r["uid"]: r for r in load(base / "records.json")}
    refs = {name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups}
    comparisons = []
    for (name, method, arm), r in rows.items():
        control = rows[name, "baseline", arm]
        for j, s in enumerate("AB"):
            assert (
                control["lead" + s] == r["lead" + s]
                and control["role" + s] == r["role" + s]
            )
            uid = r["id" + s]
            if uid != "0":
                stored = claims[uid,]["role"]
                assert stored == r["role" + s] or (
                    stored == "2" and r["role" + s] == "1"
                )
            old = control["id" + s]
            if uid == old or method == "baseline":
                continue
            chosen = rec[int(uid if uid != "0" else old)]
            source = day = ""
            if name in refs:
                groups, dates = refs[name]
                source = int(chosen["turn"] in groups[j])
                day = int(
                    compatible([chosen[k] for k in ("year", "month", "day")], dates[j])
                )
            comparisons.append(
                {
                    "name": name,
                    "side": s,
                    "method": method,
                    "arm": arm,
                    "role": requests[name, s]["role"],
                    "before": old,
                    "after": uid,
                    "source": source,
                    "day": day,
                }
            )
    if comparisons:
        save(out / "changes.csv", comparisons)
    else:
        (out / "changes.csv").write_text(
            "name,side,method,arm,role,before,after,source,day\n"
        )
    truth = keyed(gn / "routes-key.csv", "id")
    summary = []
    for arm in ("arrival", "final"):
        c = Counter()
        for r in csv_rows(out / "sightings.csv"):
            if r["arm"] != arm:
                continue
            t = truth[r["report"],]
            c["relay_errors"] += int(r["relay"]) != int(t["origin"] != r["report"])
            if t["origin"] != r["report"]:
                assert not r["witness_vehicle"]
                continue
            c["origins"] += 1
            c["direct_cues"] += int(r["witness"])
            v = r["witness_vehicle"]
            c["withheld" if not v else "correct" if v == t["entity"] else "wrong"] += 1
        assert c["origins"] == 18
        summary.append(
            {
                "arm": arm,
                **{
                    k: c[k]
                    for k in (
                        "origins",
                        "direct_cues",
                        "correct",
                        "wrong",
                        "withheld",
                        "relay_errors",
                    )
                },
            }
        )
    save(out / "witness.csv", summary)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
