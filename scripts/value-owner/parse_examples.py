import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

from examples import fixtures, reports

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bound-reader"))
from dependencies import syntax

if __name__ == "__main__":
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    work = [(str(i), t) for i, (t, _) in enumerate(fixtures())] + [
        (r["id"], r["text"]) for r in reports()
    ]
    Path(sys.argv[1]).write_text(json.dumps(dict(syntax(nlp, work)), sort_keys=True))
