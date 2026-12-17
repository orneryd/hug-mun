"""Same-index query ablations. No task labels, gold IDs, types or answers."""

import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from zipfile import ZipFile

from client import DB, query
from run_store import observed, terms

WN = "cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59"
PART = re.compile(r"[^\W_]+")
RESERVED = {"or", "not", "and", "to"}
FAMILIES = ("names", "dates", "numbers")
ARMS = ("control", *FAMILIES, "preserve", "expand", "combined")


def dictionary(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == WN
    lookup = {}
    with ZipFile(path) as z:
        for part, pos in [("noun", "NOUN"), ("verb", "VERB"), ("adj", "ADJ")]:
            data = z.read("wordnet/data." + part)
            for raw in z.read("wordnet/index." + part).splitlines():
                if raw.startswith(b" "):
                    continue
                line = raw.split()
                word = line[0].decode()
                if not word.isalpha() or len(word) < 3:
                    continue
                offset = int(line[6 + int(line[3])])
                fields = data[offset : data.index(b"\n", offset)].decode().split()
                options = [
                    s.lower()
                    for s in fields[4 : 4 + int(fields[3], 16) * 2 : 2]
                    if s.isalpha()
                    and len(s) >= 3
                    and s.lower() != word
                    and s.lower() not in RESERVED
                ]
                if options:
                    lookup[pos, word] = options[0]
    return lookup


def init(path):
    global syn, nlp
    import spacy

    nlp = spacy.load("en_core_web_sm")
    assert nlp.meta["version"] == "3.8.0"
    syn = dictionary(path)


def vocabulary(rows):
    return {word for r in rows for word in PART.findall(r["terms"].lower())}


def variants(doc, synonyms, indexed=None):
    base = terms(doc).split()
    missing = {k: [] for k in FAMILIES}
    extra = []
    for t in doc:
        word = t.lemma_.lower()
        parts = PART.findall(t.text.lower())
        added = [v for v in parts if v not in base and v not in RESERVED]
        if (
            t.pos_ == "PROPN"
            or t.ent_type_
            in {"PERSON", "ORG", "GPE", "LOC", "PRODUCT", "FAC", "EVENT", "WORK_OF_ART"}
            or (any(c.isdigit() for c in t.text) and any(c.isalpha() for c in t.text))
            or (indexed is None and t.text.isupper())
        ):
            named = t.ent_type_ in {"PERSON", "ORG", "GPE", "LOC"}
            missing["names"].extend(
                a
                for a in added
                if any(c.isalpha() for c in a)
                and (indexed is None or named or (len(a) > 1 and not t.is_stop))
            )
        if t.ent_type_ in {"DATE", "TIME"}:
            missing["dates"].extend(a for a in added if not t.is_stop or a.isdigit())
        missing["numbers"].extend(
            a
            for a in added
            if sum(c.isdigit() for c in a) >= (1 if indexed is None else 2)
        )
        if (
            word in base
            and (x := synonyms.get((t.pos_, word)))
            and x not in base
            and x not in extra
            and (indexed is None or (word not in indexed and x in indexed))
        ):
            extra.append(x)
    keep = [v for words in missing.values() for v in words]
    changes = {
        "control": [],
        **missing,
        "preserve": keep,
        "expand": extra[:4],
        "combined": keep + extra[:4],
    }
    return {k: " ".join(dict.fromkeys(base + v)) for k, v in changes.items()}


def run(root, key, restricted):
    dest = root / "trial" / key
    dest.mkdir(exist_ok=True)
    out = dest / "result.json"
    if out.exists():
        return key, "cached"
    msgs = dict(json.loads((root / "inputs" / (key + ".json")).read_text()))
    data = (root / "parsed" / (key + ".jsonl")).read_bytes()
    meta = json.loads((root / "runs" / key / "sealed.json").read_text())
    assert meta["hash"] == hashlib.sha256(data).hexdigest()
    rows = [json.loads(line) for line in data.splitlines()]
    lookup = {(r["src"], r["start"]): r for r in rows}
    with DB(root / "probe", dest / "db.log") as db:
        db.schema()
        insert = query("observe")
        for i in range(0, len(rows), 512):
            batch = [observed(key, r, msgs[r["src"]]) for r in rows[i : i + 512]]
            db.run(insert, {"scope": key, "rows": batch})
        assert db.run("MATCH (o:Observation) RETURN count(o)") == [[len(rows)]]
        texts = json.loads((root / "questions" / (key + ".json")).read_text())
        output = []
        indexed = vocabulary(rows) if restricted else None
        for doc in nlp.pipe(texts):
            variants_ = variants(doc, syn, indexed)
            hits = {}
            for term in dict.fromkeys(variants_.values()):
                positions = (
                    db.run(
                        query("timeline"), {"scope": key, "terms": term, "limit": 96}
                    )
                    if term
                    else []
                )
                assert len(positions) <= 96 and [
                    tuple(p[:2]) for p in positions
                ] == sorted({tuple(p[:2]) for p in positions})
                for p in positions:
                    record = observed(key, lookup[tuple(p[:2])], msgs[p[0]])
                    assert p[2:] == [
                        record[k]
                        for k in ("mode", "actor", "action", "target", "numbers")
                    ]
                hits[term] = positions
            output.append({"queries": variants_, "hits": hits})
        assert len(output) == 20
        out.write_text(json.dumps(output, ensure_ascii=False))
    return key, sum(len(x["hits"]) for x in output)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "trial").mkdir(exist_ok=True)
    keys = sorted((root / "parsed").glob("*.jsonl"), key=lambda x: -x.stat().st_size)
    assert len(keys) == 100
    with ProcessPoolExecutor(
        max_workers=2, initializer=init, initargs=(root / "wordnet.zip",)
    ) as pool:
        for job in as_completed(
            [
                pool.submit(run, root, p.stem, sys.argv[2:] == ["--restricted"])
                for p in keys
            ]
        ):
            print(*job.result(), flush=True)
