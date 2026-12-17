"""Independent isolated stores. Inputs seal before any query text is opened."""

import hashlib
import json
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from client import DB, query

NUMBER = re.compile(r"(?<!\w)[+-]?\d+(?:[,.]\d+)*(?:\s?(?:%|[A-Za-z]{1,14}\b))?")


def observed(scope, raw, text):
    row = dict(raw)
    row["key"] = json.dumps([scope, raw["key"]], separators=(",", ":"))
    span = text[raw["start"] : raw["stop"]]
    assert re.sub(r"\s+", " ", span).strip()[:144] == row.pop("detail")
    row["numbers"] = " | ".join(NUMBER.findall(span))[:100]
    return row


def render(rows):
    lines = []
    for row in rows:
        line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        if sum(len(s) + 1 for s in lines) + len(line) > 16000:
            break
        lines.append(line)
    return "\n".join(lines)


def load_parser():
    import spacy

    global nlp
    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    assert nlp.meta["version"] == "3.8.0"


def terms(doc):
    return " ".join(
        dict.fromkeys(
            t.lemma_.lower()
            for t in doc
            if not t.is_stop
            and t.pos_ in {"NOUN", "PROPN", "VERB", "ADJ", "NUM"}
            and t.is_alpha
        )
    )


def run(root, base, key):
    folder = root / "runs" / key
    folder.mkdir(exist_ok=True)
    output = folder / "result.json"
    if output.exists():
        return key, "cached"
    start = time.monotonic()
    data = (root / "parsed" / (key + ".jsonl")).read_bytes()
    msgs = dict(json.loads((root / "inputs" / (key + ".json")).read_text()))
    records = [json.loads(line) for line in data.splitlines()]
    lookup = {(r["src"], r["start"]): r for r in records}
    assert len(lookup) == len(records)
    with DB(root / "probe", folder / "db.log") as db:
        db.schema()
        stmt = query("observe")
        for i in range(0, len(records), 512):
            batch = [observed(key, r, msgs[r["src"]]) for r in records[i : i + 512]]
            db.run(stmt, {"scope": key, "rows": batch})
        count = db.run("MATCH (n:Observation) RETURN count(n)")
        assert count == [[len(records)]], (key, count, len(records))
        meta = {
            "rows": len(records),
            "sources": len(msgs),
            "indexed_sources": len({k[0] for k in lookup}),
            "hash": hashlib.sha256(data).hexdigest(),
        }
        (folder / "sealed.json").write_text(json.dumps(meta))
        # Input to the read compiler contains only the user's question.
        questions = json.loads((base / (key + ".json")).read_text())
        answers = []
        for doc in nlp.pipe(questions):
            search = terms(doc)
            arm = {}
            for limit in (24, 96):
                params = {"scope": key, "terms": search, "limit": limit}
                rows = db.run(query("timeline"), params) if search else []
                positions = [tuple(row[:2]) for row in rows]
                assert positions == sorted(set(positions)) and len(rows) <= limit, (
                    key,
                    len(rows),
                    positions[:5],
                )
                for row in rows:
                    raw = lookup[tuple(row[:2])]
                    expected = observed(key, raw, msgs[raw["src"]])
                    assert row[2:] == [
                        expected[k]
                        for k in ("mode", "actor", "action", "target", "numbers")
                    ], (key, row[:2])
                arm[str(limit)] = rows
            answers.append(arm)
        assert len(answers) == 20
        output.write_text(json.dumps(answers, ensure_ascii=False))
    return key, len(records), round(time.monotonic() - start, 2)


if __name__ == "__main__":
    root, base = map(Path, sys.argv[1:3])
    if len(sys.argv) > 3:
        load_parser()
        print(run(root, base, sys.argv[3]))
    else:
        keys = [p.stem for p in (root / "parsed").glob("*.jsonl")]
        assert len(keys) == 100
        keys.sort(
            key=lambda k: (
                int(k.split("-")[1]) > 2,
                -(root / "parsed" / (k + ".jsonl")).stat().st_size,
            )
        )
        with ProcessPoolExecutor(max_workers=3, initializer=load_parser) as pool:
            for job in as_completed(
                [pool.submit(run, root, base, key) for key in keys]
            ):
                print(*job.result(), flush=True)
