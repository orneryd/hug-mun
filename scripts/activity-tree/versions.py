"""Run after sealing. Reconstruct the second label export from corrected rubric files."""
import hashlib
import json
import sys
from pathlib import Path


def convert(original, overlay, dest, histories=("01", "02", "08", "13")):
    dest.mkdir(exist_ok=True)
    hashes = {}
    for suffix in histories:
        name = "100K-" + suffix
        source = (original / (name+".json")).read_bytes()
        corrected = (overlay / name / "rubrics.json").read_bytes()
        panel = json.loads(source)
        by_category = json.loads(corrected)
        order = list(dict.fromkeys(row[0] for row in panel["questions"]))
        assert set(order) == set(by_category)
        questions = [[cat, q["question"], q.get("source_chat_ids")]
                     for cat in order for q in by_category[cat]]
        if questions != panel["questions"] or len(questions) != 20:
            raise ValueError("different question or evidence panel "+name)
        panel["questions"] = questions
        (dest / (name+".json")).write_text(json.dumps(panel))
        hashes[name] = dict(originalExport=hashlib.sha256(source).hexdigest(),
                            correctedRubrics=hashlib.sha256(corrected).hexdigest(),
                            identicalQuestionsAndCitations=len(questions))
    print(json.dumps(hashes, indent=2))


if __name__ == "__main__":
    convert(*map(Path, sys.argv[1:4]), **({"histories": sys.argv[4:]} if len(sys.argv)>4 else {}))
