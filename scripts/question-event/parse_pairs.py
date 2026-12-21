"""Parse only the retrospective audit, in an isolated directory after retrieval."""

import json
import sys
from pathlib import Path

from parse_questions import en_core_web_sm, frames, spacy


def run(out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    batch = json.loads((out / "probe_input.json").read_text())
    docs = nlp.pipe((t for _, _, texts in batch for t in texts), batch_size=32)
    items = [
        [q, rows, [[text, list(frames(next(docs)))] for text in texts]]
        for q, rows, texts in batch
    ]
    assert next(docs, None) is None
    (out / "diagnostic.json").write_text(json.dumps(items))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
