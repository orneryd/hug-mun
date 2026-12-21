"""Parse request text only. Use the published action-row extractor unchanged."""

import csv
import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "action-rows"))
from extract import frames


def run(x, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    files = sorted(
        f for f in (x / "queries").glob("*.json") if not f.name.startswith("fiction")
    )
    assert len(files) == 100
    jobs = {
        f.stem: [r["text"] for r in json.loads(f.read_text())["reads"]] for f in files
    }
    root = Path(__file__).resolve().parents[2]
    with (root / "notes/ai-generated/temporal-agreement/reports.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    jobs["fiction"] = [r["text"] for r in rows]
    docs = nlp.pipe((t for batch in jobs.values() for t in batch), batch_size=32)
    data = {}
    for scope, batch in jobs.items():
        data[scope] = []
        for text in batch:
            doc = next(docs)
            assert doc.text == text
            data[scope].append([text, list(frames(doc))])
    assert next(docs, None) is None
    data["fiction"] = {r["id"]: v for r, v in zip(rows, data["fiction"], strict=True)}
    (out / "questions.json").write_text(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
