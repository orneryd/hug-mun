import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bound-reader"))
from dependencies import syntax

if __name__ == "__main__":
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    cases = json.loads(Path(__file__).with_name("controls.json").read_text())
    Path(sys.argv[1]).write_text(
        json.dumps(list(syntax(nlp, [(x,) for x, _ in cases])))
    )
