"""After grading, force correct operations only to estimate losses in the host."""

import json
import sys
from pathlib import Path
from fit import PLUGIN


def cases():
    for name, path, aliases in [
        (
            "typed",
            PLUGIN / "demo/panel.jsonl",
            ["blue bike", "insurance claim", "checkout service", "northbound shipment"],
        ),
        ("fresh", PLUGIN / "demo/fresh.jsonl", ["opal crane"]),
        ("new", Path(__file__).with_name("new.jsonl"), ["cobalt winch"]),
    ]:
        i = 0
        for line in path.read_text().splitlines():
            item = json.loads(line)
            q = item["text"].replace("send back", "return")
            for alias in aliases:
                i += 1
                yield (
                    name,
                    i,
                    item["op"],
                    q.replace("@", alias),
                    q.replace("@", "[term]"),
                )


if __name__ == "__main__":
    labels = {}
    for _, _, op, raw, masked in cases():
        for text in (raw, masked):
            assert labels.setdefault(text, [op]) == [op]
    (Path(sys.argv[1]) / "oracle.json").write_text(json.dumps(labels))
