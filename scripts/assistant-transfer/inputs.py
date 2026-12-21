"""Enumerate every raw and resolved operation input without consulting labels."""

import sys
import json
import random
from pathlib import Path
from fit import PLUGIN, curriculum

questions = set()
trained = {" ".join(q.lower().split()) for q, _ in curriculum()}
for path, aliases in [
    (
        PLUGIN / "demo/panel.jsonl",
        ["blue bike", "insurance claim", "checkout service", "northbound shipment"],
    ),
    (PLUGIN / "demo/fresh.jsonl", ["opal crane"]),
    (Path(__file__).with_name("new.jsonl"), ["cobalt winch"]),
]:
    for line in path.read_text().splitlines():
        q = json.loads(line)["text"].replace("send back", "return")
        masked = q.replace("@", "[term]")
        if path.name == "new.jsonl":
            assert " ".join(masked.lower().split()) not in trained
        questions.add(masked)
        for term in aliases:
            questions.add(q.replace("@", term))
samples = sorted(questions)
random.Random(137).shuffle(samples)
(Path(sys.argv[1]) / "inputs.json").write_text(json.dumps(samples))
print(len(samples))
