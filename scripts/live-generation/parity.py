"""Generate native selector parity references for both published artifacts."""

import sys, json, re
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "evidence" / "heimdall-assistant"))
from train import classify

out, models = map(Path, sys.argv[1:])
for bits in (2, 8):
    model = json.loads((models / f"router-{bits}.json").read_text())
    with (out / f"parity-{bits}.jsonl").open("w") as f:
        for line in (here / "panel.jsonl").read_text().splitlines():
            q = json.loads(line)["Text"]
            q = re.sub(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "[date]", q)
            masked = re.sub(r'"[^"]+"', "[term]", q)
            resolved = re.sub(
                r"indigo lift|amber gate|north depot|opal crane", "[term]", masked
            )
            for text in dict.fromkeys([masked, resolved]):
                print(json.dumps(dict(Text=text, Choice=classify(model, text))), file=f)
