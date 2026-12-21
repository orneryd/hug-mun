"""Record cue-sentence boundaries without reading questions or scoring keys."""

import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

from parse_links import cues


def run(out):
    wanted = {}
    for k, src, pairs in map(
        json.loads, (out / "syntax.jsonl").read_text().splitlines()
    ):
        if k not in {"fiction", "test"} and pairs:
            wanted.setdefault(k, {})[src] = pairs
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"

    def texts():
        for k, by in wanted.items():
            for r in json.loads((out / "input" / (k + ".json")).read_text())["reports"]:
                if r["id"] in by:
                    yield r["text"], (k, r["id"])

    data = {}
    for doc, (k, src) in nlp.pipe(texts(), as_tuples=True, batch_size=32):
        pairs = wanted[k][src]
        assert cues(doc) == pairs
        data.setdefault(k, {})[src] = [
            [x.sent.start_char, x.sent.end_char]
            for x in doc
            if x.idx in {v[2] for v in pairs}
        ]
        assert len(data[k][src]) == len(pairs)
    (out / "sentences.json").write_text(json.dumps(data))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
