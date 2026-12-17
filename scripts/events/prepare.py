"""Verify extract offsets, count field coverage and prepare the paired keyword indexes."""
from collections import Counter
import json
from pathlib import Path
import sqlite3
import sys

FIELDS = ("action", "subject", "object", "when", "where", "modifier", "detail")


def check(text, record):
    sentences = record["sentences"]
    spans = record["spans"]
    if not sentences:
        if record["text"] != text or spans:
            raise ValueError("invalid fallback")
        return set()
    if not 1 <= len(spans) <= 40 or len(sentences) > 2:
        raise ValueError("invalid extract size")
    end = 0
    for a, b in sentences:
        if not end <= a < b <= len(text):
            raise ValueError("invalid source sentence")
        end = b
    end = 0
    for a, b, role in spans:
        if (role not in FIELDS or a < end or b <= a
                or not any(i <= a and b <= j for i, j in sentences)):
            raise ValueError("invalid source token")
        end = b
    if " ".join(text[a:b] for a, b, _ in spans) != record["text"]:
        raise ValueError("source mismatch")
    return {role for _, _, role in spans}


def normalize(texts):
    """Apply exactly the SQLite Porter analyzer used in both earlier studies."""
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE docs USING fts5(text, tokenize='porter unicode61')")
        db.execute("CREATE VIRTUAL TABLE terms USING fts5vocab(docs, instance)")
        db.executemany("INSERT INTO docs VALUES (?)", ((t,) for t in texts))
        out = [[] for _ in texts]
        for doc, term in db.execute("SELECT doc, term FROM terms ORDER BY doc, offset"):
            out[doc-1].append(term)
        return [" ".join(words) for words in out]
    finally:
        db.close()


def build(previous, work):
    data = json.loads((previous / "input.json").read_text())
    stem = json.loads((previous / "stem.json").read_text())
    sections = json.loads((previous / "sections.json").read_text())
    labels = {key: f"{thread}Section{j}" for thread, parts in sections.items()
              for j, ids in enumerate(parts) for key in ids}
    stats = Counter({k: 0 for k in FIELDS})
    texts, extracts, items = [], [], []
    with (work / "records.jsonl").open() as src:
        for line, (key, v) in zip(src, data["turns"].items(), strict=True):
            record = json.loads(line)
            assert key == record["id"] and v["role"] == "user"
            roles = check(v["text"], record)
            stats.update(roles)
            stats["fallback"] += int(not roles)
            stats["linked_spans"] += len(record["spans"])
            stats["source_chars"] += len(v["text"])
            stats["index_chars"] += len(record["text"])
            stats["messages"] += 1
            texts.append(v["text"])
            extracts.append(record["text"])
            items.append(dict(id=key, scope=v["conv"], section=labels[key]))
    left, right = normalize(texts), normalize(extracts)
    for item, whole, extract in zip(items, left, right, strict=True):
        assert whole == stem["turns"][item["id"]]["text"]
        item.update(text=whole, stem=extract)
        stats["identical_terms"] += int(whole == extract)
    stats["source_terms"] = sum(len(t.split()) for t in left)
    stats["event_terms"] = sum(len(t.split()) for t in right)
    queries = [dict(scope=q["conv"], kw=q["kw"], stem=q["kw"], depth=40)
               for q in stem["queries"]]
    assert len(queries) == 70 and len(items) == len(labels)
    (work / "request.json").write_text(json.dumps(dict(items=items, queries=queries)))
    (work / "counts.json").write_text(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
