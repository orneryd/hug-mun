"""Separate caller-ID retrieval experiment. First-person ownership is insufficient."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from clauses import LIMIT, csv_rows
from client import DB
from endpoint_refs import fragments
from independent_gate import features, keys
from measure import save, sha
from reader import digest, load
from resolve_audit import labels
from subject_index import action
from subject_trial import pack, rerank

SELF = re.compile(
    r"^(?:when |when did |did )?i(?:'ve|’ve)? (?:had |have |first |finally |already )?([a-z]+)\b"
)
LOOKUP = """MATCH (a:ReportedAction {subject:$uid,action:$action})
WHERE a.scope=$scope RETURN a.turn,a.source ORDER BY a.turn DESC, a.source"""
ARMS = ("hybrid", "caller", "overlap", "details")
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\w|\.\d)")
GRAMMAR = features(
    "a the an in at on from my our his her its their as with for and or of by to that this during into was were be is am are had has have"
)


def details(q, record):
    m = SELF.match(q.strip().casefold())
    if not m:
        return False
    rest = q.strip()[m.end() :]
    wanted = features(rest) - GRAMMAR
    return (
        bool(wanted)
        and wanted <= set(record["terms"])
        and keys(q) <= set(map(tuple, record["keys"]))
        and set(NUMBER.findall(rest)) <= set(NUMBER.findall(record["quote"]))
    )


def bind(scope, caller, reference):
    m = SELF.match(reference.strip().casefold())
    if not m or not caller or caller[0] != scope or not caller[1]:
        return None
    return {"scope": scope, "uid": caller[1], "action": action(m[1])}


def matches(q, x):
    query_terms = features(q) - {x["action"]}
    return bool(query_terms & set(x["terms"])) and keys(q) <= set(map(tuple, x["keys"]))


def build(db, prior, ref):
    hashes = {
        r["path"]: r["sha256"]
        for r in csv_rows(ref.parent / "temporal-assertions/hashes.csv")
    }
    assert sha(prior / "inventory.csv") == hashes["inventory.csv"]
    records = {}
    speakers = {}
    db.run("CREATE INDEX caller_action FOR (a:ReportedAction) ON (a.subject,a.action)")
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        path = prior / "index" / (scope + ".json")
        assert sha(path) == inv["index"]
        speakers[scope] = (scope, digest([scope, "narrator"]))
        batch = []
        for x in load(path):
            if x["method"] != "direct" or x["actor"] != "i":
                continue
            assert x["scope"] == scope and x["key"] not in records
            records[x["key"]] = x
            batch.append(
                {
                    "scope": scope,
                    "uid": speakers[scope][1],
                    "action": action(x["action"]),
                    "source": x["key"],
                    "turn": x["turn"],
                }
            )
        if batch:
            db.run(
                """UNWIND $rows AS x CREATE (:ReportedAction {scope:x.scope,subject:x.uid,
             action:x.action,source:x.source,turn:x.turn})""",
                {"rows": batch},
            )
    assert (
        db.run("MATCH (a:ReportedAction) RETURN count(a)")
        == [[len(records)]]
        == [[1241]]
    )
    return records, speakers


def run(f, prior, ref, prev, lab):
    with DB(lab / "ledgerprobe", lab / "speaker.log") as db:
        records, speakers = build(db, prior, ref)
        frozen = {
            r["path"]: r["sha256"]
            for r in csv_rows(ref.parent / "temporal-independent/hashes.csv")
        }
        for rel in ("ranks.json", "split/packets.json"):
            assert sha(prev / rel) == frozen[rel]
        ranks = load(prev / "ranks.json")
        packets = load(prev / "split/packets.json")
        out = []
        for name, p in sorted(packets.items()):
            scope = name.rsplit("-", 1)[0]
            refs = fragments(p["question"])
            raw = None
            predictions = []
            for j, k in enumerate("AB"):
                q = refs[j] if refs else ""
                ranked = ranks[name + k]["rrf"] if refs else []
                params = bind(scope, speakers[scope], q)
                rows = db.run(LOOKUP, params) if params else []
                for t, key in rows:
                    x = records[key]
                    assert (scope, t, params["action"]) == (
                        x["scope"],
                        x["turn"],
                        action(x["action"]),
                    )
                keep = [row for row in rows if matches(q, records[row[1]])]
                exact = [
                    row
                    for row in rows
                    if row[0] in ranked and details(q, records[row[1]])
                ]
                if len({row[0] for row in exact}) != 1:
                    exact = []
                predictions.append((ranked, params, rows, keep, exact))
            for arm in ARMS:
                sides = []
                added = set()
                for ranked, params, rows, keep, exact in predictions:
                    hits = {
                        "hybrid": [],
                        "caller": rows,
                        "overlap": keep,
                        "details": exact,
                    }[arm]
                    new = rerank(ranked, hits)
                    added.update(x[0] for x in hits if x[0] in new)
                    sides.append(
                        {
                            "bound": int(bool(params)),
                            "matched": int(bool(hits)),
                            "changed": int(new != ranked),
                            "ids": new,
                        }
                    )
                if added and raw is None:
                    raw = dict(load(f / "inputs" / (scope + ".json")))
                updated = pack(p, raw, [x["ids"] for x in sides], added)
                assert len(updated["evidence"]) <= LIMIT
                out.append(
                    {
                        "name": name,
                        "arm": arm,
                        "sides": sides,
                        "same": p == updated,
                        "packet": digest(updated["evidence"]),
                        "chars": len(updated["evidence"]),
                    }
                )
        assert len(out) == 200 * len(ARMS)
        (lab / "caller.json").write_text(json.dumps(out))


def grade(b, lab, n):
    gold = {name: g for name, _, _, g in labels(b)}
    stats = {arm: Counter() for arm in ARMS}
    reference = {}
    changes = []
    for r in load(lab / "caller.json"):
        name, arm = r["name"], r["arm"]
        c = stats[arm]
        c["n"] += 1
        c["changed_packets"] += int(not r["same"])
        c["max_chars"] = max(c["max_chars"], r["chars"])
        for i, x in enumerate(r["sides"]):
            for k in ("bound", "matched", "changed"):
                c[k] += x[k]
            if not gold[name]:
                continue
            targets = gold[name][i]
            c["eligible"] += 1
            for k in (1, 24):
                hit = int(bool(targets & set(x["ids"][:k])))
                if arm == "hybrid":
                    reference[name, i, k] = hit
                diff = hit - reference[name, i, k]
                c[f"hit{k}"] += hit
                c[f"gain{k}"] += int(diff > 0)
                c[f"loss{k}"] += int(diff < 0)
                if diff:
                    changes.append(
                        {
                            "name": name,
                            "side": "ab"[i],
                            "arm": arm,
                            "k": k,
                            "delta": diff,
                        }
                    )
    rows = [{"arm": arm, **dict(c)} for arm, c in stats.items()]
    print(rows)
    save(n / "caller.csv", rows)
    if changes:
        save(n / "deltas.csv", changes)


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
