"""Ingest masked linguistic frames separately from calendar values."""

import json
import sys
from pathlib import Path

from agreement_cypher import write_batches
from client import DB
from identity_slots import Frame, read
from identity_slots_inputs import graphs, mask
from measure import save, sha


def ingest(notes, prior, lab):
    lookup = read(lab)
    out = lab / "frames"
    out.mkdir()
    rows = []
    for scope, bank in graphs(notes, prior):
        sources = []
        entries = []
        for turn, spans in bank.items():
            for a, b, body, _, _, dates in spans:
                if not dates:
                    continue
                uid = len(sources) + 1
                sources.append({"id": uid, "turn": int(turn), "lo": a, "hi": b})
                for i, r in enumerate(lookup[mask(body)]):
                    entries.append(
                        {
                            "uid": uid,
                            "pos": i,
                            "actor": r.actor,
                            "action": r.action,
                            "objects": json.dumps(r.objects),
                            "negative": r.negative,
                            "subject": r.subject,
                        }
                    )
        with DB(prior / "probe", out / (scope + ".log")) as db:
            db.run(
                "CREATE CONSTRAINT source_uid FOR (s:Assertion) REQUIRE s.uid IS NODE KEY"
            )
            write_batches(
                db,
                "UNWIND $batch AS x CREATE (:Assertion {uid:x.id,source:x.turn,lo:x.lo,hi:x.hi})",
                sources,
            )
            write_batches(
                db,
                """UNWIND $batch AS x MATCH (s:Assertion {uid:x.uid})
              CREATE (s)-[:PROPOSES]->(:ActionFrame {pos:x.pos,actor:x.actor,action:x.action,
                         objects:x.objects,negative:x.negative,subject:x.subject})""",
                entries,
            )
            actual = db.run("""MATCH (s:Assertion)-[:PROPOSES]->(f:ActionFrame)
              RETURN s.uid,s.source,s.lo,s.hi,f.pos,f.actor,f.action,f.objects,f.negative,f.subject""")
        expected = [
            [r["uid"], *list(sources[r["uid"] - 1].values())[1:], *list(r.values())[1:]]
            for r in entries
        ]
        assert sorted(actual) == expected
        path = out / (scope + ".json")
        path.write_text(json.dumps(sorted(actual)))
        rows.append(
            {
                "scope": scope,
                "statements": len(sources),
                "frames": len(entries),
                **{
                    k: sum(bool(r[k]) for r in entries)
                    for k in ("actor", "action", "negative")
                },
                "objects": sum(r["objects"] != "[]" for r in entries),
                "sha": sha(path),
            }
        )
        if len(rows) % 20 == 0:
            print(len(rows), "indexed", flush=True)
    assert len(rows) == 100
    save(lab / "graphs.csv", rows)


def load_frames(path):
    result = {}
    for _, turn, a, b, pos, actor, action, objects, negative, subject in json.loads(
        path.read_text()
    ):
        xs = result.setdefault((turn, a, b), [])
        assert pos == len(xs)
        xs.append(Frame(actor, action, tuple(json.loads(objects)), negative, subject))
    return result


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
