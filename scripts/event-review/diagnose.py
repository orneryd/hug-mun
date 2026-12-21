"""Post-score diagnostic only. Give all returned neighbors free space without eviction."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import LIMITS
from dialogue_pack import chats
from dual_pack import flatten, sources
from incident_cursor import grade, options
from incident_follow import propose
from inventory import addresses
from measure import save
from page import Reader


def diagnose(s, run, output):
    output.mkdir(parents=True)
    counts = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        name = scope + ".json"
        path = run / "native/walks" / name
        if not path.exists():
            continue
        results = json.loads(path.read_text())
        reader = Reader(s / "chain-reader-v1/final/chains", scope)
        replies = dict(zip(reader.keys, reader.replies, strict=True))
        ix, _ = addresses(ts)
        qs = [q for group in ast.literal_eval(meta).values() for q in group]
        raw = json.loads((s / "event-delivery-v1/warning/results" / name).read_text())
        _, pages = json.loads((run / "main/pages" / name).read_text())
        for i, (q, record, page) in enumerate(zip(qs, raw, pages, strict=True)):
            ids = q.get("source_chat_ids")
            if sources(ids, ix)[0] not in ("valid", "nonuser"):
                continue
            target = {ix[k][0] for k in flatten(ids)}
            for cap in LIMITS:
                trace = results.get(f"{i}/{cap}")
                if not trace:
                    continue
                base = {k for k, _, span in record[str(cap)]["notice"] if not span}
                base.update(page[str(cap)]["disputes"]["more"])
                missing = target - base
                proposed = {k for u in trace["neighbors"] for k in (u, replies[u]) if k}
                counts[cap].update(
                    eligible_scored=1,
                    incomplete=int(bool(missing)),
                    missing=len(missing),
                    additional=len(missing & proposed),
                    any_help=int(bool(missing & proposed)),
                    could_complete=int(bool(missing) and missing <= proposed),
                )
    save(output / "available.csv", [dict(cap=c, **counts[c]) for c in LIMITS])
    candidates = {
        (r["stage"], r["source"]): options(r)
        for r in propose(s / "evidence-stop-v1/native")
    }
    upper = []
    for row in json.loads((run / "main/incidents.json").read_text()):
        if row["arm"] != "ordinary":
            continue
        stage, src = row["stage"], row["source"]
        trace = json.loads(
            (run / "native/walks" / f"fiction-{stage}-{src}.json").read_text()
        )["seed"]
        opts = candidates[stage, src]
        row["links"].update({k: opts[k] for k in trace["neighbors"] if k in opts})
        upper.append(dict(row, arm="free_neighbors", bytes=0))
    assert len(upper) == 108
    (output / "incidents.json").write_text(json.dumps(upper, sort_keys=True))
    grade(output)


if __name__ == "__main__":
    diagnose(*map(Path, sys.argv[1:]))
