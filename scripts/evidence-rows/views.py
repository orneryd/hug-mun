"""Turn versioned domain projections into ordinary NornicDB rows."""

import json
import sys
from pathlib import Path


def view_rows(data):
    for slot, records in data["series"].items():
        for record in records:
            p = record["payload"]
            if "joint" in p:
                fields = ["actor", "minute", "joint"]
            elif "order" in p:
                fields = ["order"]
            else:
                fields = ["place"]
            for field in fields:
                x = p if field == "place" else p[field]

                def show(v):
                    return (
                        json.dumps(v, separators=(",", ":"))
                        if isinstance(v, list)
                        else str(v)
                    )

                basis = {
                    k: v
                    for k, v in p.items()
                    if k
                    in (
                        "source",
                        "place",
                        "origins",
                        "support",
                        "sources",
                        "retired",
                        "expired",
                    )
                }
                yield {
                    "slot": slot,
                    "field": field,
                    "since": record["since"],
                    "stop": record["until"],
                    "value": None if x["value"] is None else show(x["value"]),
                    "status": x["status"],
                    "need": x["need"],
                    "alternatives": [show(v) for v in x["alternatives"]],
                    "basis": json.dumps(basis, sort_keys=True),
                }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    (out / "views.json").write_text(
        json.dumps(list(view_rows(json.loads((out / "domains.json").read_text()))))
    )
