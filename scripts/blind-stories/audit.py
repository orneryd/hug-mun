"""Exploratory offline check of saved deliveries. Never calls search or changes annotations."""
import csv
import json
import sys
from pathlib import Path


def audit(data):
    study = Path(__file__).resolve().parents[2] / "notes/ai-generated/blind-stories"
    out = {}
    for name in ("A05", "B05", "A14", "B14"):
        with (study / (name + ".tsv")).open() as f:
            topics = {row["key"]: row["topic"] for row in csv.DictReader(f, delimiter="\t")}
        for k, v in list(topics.items()):
            topics["a" + str(int(k[1:]) + 1)] = v
        fresh = json.loads((study / (name[1:] + ".gold")).read_text())
        reads = json.loads((data / (name + ".search")).read_text())
        assert len(reads) == 28
        result = {"same": 0, "empty": 0, "walks": 0, "missed": []}
        for i, r in enumerate(reads):
            seed = {topics[k] for k in r["Flat"]}
            closure = {k for k in topics if topics[k] in seed}
            assert set(r["Guided"]) <= closure
            assert set(r["Direct"]) == closure == set(r["Sealed"])
            assert len(r["Equal"]) == len(r["Sealed"]) == len(closure)
            result["same"] += 1
            result["empty"] += r["Empty"]
            result["walks"] += r["Walks"]
            if i < len(fresh):
                for k in fresh[i]["ids"]:
                    if k not in closure:
                        result["missed"].append(dict(question=i+1, source=k,
                            topic=topics[k], seeded=sorted(seed), in_equal=k in r["Equal"]))
        out[name] = result
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
