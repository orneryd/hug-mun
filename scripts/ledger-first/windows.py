"""Repeat the same read while retaining a small local source window per mention."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import run_store as store
from client import DB, query


def excerpt(text, offset):
    return text[max(0, offset - 32) : offset + 96]


def run(root, key, folder):
    dest = root / folder / key
    dest.mkdir(exist_ok=True)
    output = dest / "result.json"
    if output.exists():
        return key, "cached"
    msgs = dict(json.loads((root / "inputs" / (key + ".json")).read_text()))
    rows = [
        json.loads(line)
        for line in (root / "parsed" / (key + ".jsonl")).read_bytes().splitlines()
    ]
    insert = query("observe").replace(
        "numbers:r.numbers", "numbers:r.numbers,quote:r.quote"
    )
    retrieve = query("timeline").replace(
        "node.mode,node.actor,node.action,node.target,node.numbers", "node.quote"
    )
    with DB(root / "probe", dest / "db.log") as db:
        db.schema()
        for i in range(0, len(rows), 512):
            batch = []
            for raw in rows[i : i + 512]:
                text = msgs[raw["src"]]
                row = store.observed(key, raw, text)
                row["quote"] = excerpt(text, raw["start"])
                batch.append(row)
            db.run(insert, {"scope": key, "rows": batch})
        assert db.run("MATCH (o:Observation) RETURN count(o)") == [[len(rows)]]
        questions = json.loads((root / "questions" / (key + ".json")).read_text())
        originals = json.loads((root / "runs" / key / "result.json").read_text())
        answers = []
        stable = []
        differences = []
        repeat = query("stable").replace("node.numbers", "node.numbers,node.quote")
        for doc, old in zip(store.nlp.pipe(questions), originals, strict=True):
            terms = store.terms(doc)
            got = (
                db.run(retrieve, {"scope": key, "limit": 96, "terms": terms})
                if terms
                else []
            )
            expected = [r[:2] for r in old["96"]]
            delta = len({tuple(r) for r in expected} - {tuple(r[:2]) for r in got})
            if [r[:2] for r in got] != expected:
                keys = [
                    json.dumps([key, f"{src}.{off}"], separators=(",", ":"))
                    for src, off in expected
                ]
                got = db.run(query("binding"), {"scope": key, "keys": keys})
                assert [r[:2] for r in got] == expected, (key, len(answers), "binding")
            trial = {}
            for cap in (24, 96):
                fresh = (
                    db.run(repeat, {"scope": key, "limit": cap, "terms": terms})
                    if terms
                    else []
                )
                assert all(r[-1] == excerpt(msgs[r[0]], r[1]) for r in fresh)
                trial[str(cap)] = [r[:-1] for r in fresh]
            stable.append(trial)
            differences.append(delta)
            assert all(q == excerpt(msgs[pos], off) for pos, off, q in got)
            answers.append(got)
        assert len(answers) == 20
        (dest / "stable.json").write_text(json.dumps(stable, ensure_ascii=False))
        (dest / "changes.json").write_text(json.dumps(differences))
        output.write_text(json.dumps(answers, ensure_ascii=False))
    return key, len(rows)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    folder = "repeat"
    (root / folder).mkdir(exist_ok=True)
    keys = [p.stem for p in (root / "parsed").glob("*.jsonl")]
    assert len(keys) == 100
    with ProcessPoolExecutor(max_workers=2, initializer=store.load_parser) as pool:
        for job in as_completed(
            [pool.submit(run, root, key, folder) for key in sorted(keys)]
        ):
            print(*job.result(), flush=True)
    assert len(list((root / folder).glob("*/result.json"))) == 100
