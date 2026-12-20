"""Use the original pure route functions without loading model clients or BEAM dependencies."""

import ast
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

repo = Path(sys.argv[1])
rev = "5defabe5909e3f35aa1cc3ee8b2bb34dc80e8dbc"


def read(name):
    return subprocess.check_output(["git", "-C", str(repo), "show", rev + ":" + name])


source = read("scripts/ledger-first/agreement_routes.py")
assert (
    hashlib.sha256(source).hexdigest()
    == "d2b6835a474ff890922e0ae4853ad7319b3ead63409ca84e61a27e8864eb244e"
)
mod = ast.parse(source)
mod.body = [
    f
    for f in mod.body
    if isinstance(f, ast.FunctionDef) and f.name in {"shortest", "possible", "score"}
]
# Only the three definitions from the hash-pinned local scoring module are compiled.
scope = {"Counter": Counter, "defaultdict": defaultdict}
exec(compile(mod, "agreement_routes.py", "exec"), scope)  # noqa: S102
shortest, possible, score = (scope[k] for k in ("shortest", "possible", "score"))


def raw(name):
    return read("notes/ai-generated/temporal-agreement/" + name).decode()


def rows(name):
    return list(csv.DictReader(raw(name).splitlines()))


spec = json.loads(raw("map.json"))
assert spec["fictional"]
anchors = spec["anchors"]
dist = shortest(spec["minimum_minutes_undirected"])
reports = rows("reports.csv")
final = max([int(r["received"]) for r in reports] + [a[-1] for a in anchors])
pack = []
for r, p in zip(reports, rows("proposals.csv"), strict=True):
    assert r["id"] == p["id"]
    z = json.loads(p["code"])
    start = int(r["received"])
    obs = {
        "received": start,
        "minute": z["minute"],
        "place": spec["places"].get(z["place"], ""),
        "pattern": "".join(z["p" + str(i)] for i in range(1, 6)),
    }
    tags = possible(obs, anchors, dist, start, False)
    windows = []
    for x in tags:
        lo = None
        for t in range(start, final + 2):
            seen = t <= final and x in (possible(obs, anchors, dist, t, True) or [])
            if seen and lo is None:
                lo = t
            if not seen and lo is not None:
                windows.append({"Entity": x, "Lo": lo, "Hi": t})
                lo = None
    pack.append(
        {
            "ID": r["id"],
            "Received": start,
            "Final": final,
            "Unknown": possible(obs, anchors, dist, start, True) is None,
            "Tags": tags,
            "Windows": windows,
        }
    )
if sys.argv[2] == "prepare":
    Path("police.json").write_text(json.dumps(pack))
elif sys.argv[2] == "score":
    results = [json.loads(x) for x in Path("police.jsonl").read_text().splitlines()]
    assert len(results) == 2 * len(pack)
    truth = {x["id"]: x for x in rows("routes-key.csv")}
    ref = {x["id"]: x for x in rows("timeline.csv")}
    judged = []
    for i, r in enumerate(pack):
        v = {"id": r["ID"], "tag": " ".join(r["Tags"])}
        for j, (arm, k) in enumerate([("arrival", "Received"), ("final", "Final")]):
            p = results[2 * i + j]
            assert (p["report"], p["at"]) == (r["ID"], r[k])
            v[arm] = "unknown" if p["unknown"] else " ".join(p["candidates"])
        assert all(v[k] == ref[v["id"]][k] for k in v)
        judged.append(v)
    with open("police.csv", "w") as f:
        scores = [score(judged, truth, "graph", a) for a in ["tag", "arrival", "final"]]
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(scores[0]))
        w.writeheader()
        w.writerows(scores)
        for s in scores:
            print(s)
