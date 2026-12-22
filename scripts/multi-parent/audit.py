"""Post-capture checks. No database calls, ranking or labeling."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

study = Path(__file__).resolve().parents[2] / "notes/ai-generated"
data = Path(sys.argv[1])
scores = json.loads((data / "tree.json").read_text())
out = {}
for who in "AB":
    for n in ("07", "17", "08", "13", "01", "02", "fiction19", "fiction26"):
        panel = who+n
        rows = json.loads((data / (panel+".tree")).read_text())
        police = n.startswith("fiction")
        available = (13 if n=="fiction19" else 20) if police else len((data / ("100K-"+n+".jsonl")).read_text().splitlines())
        counts = Counter()
        cases = []
        for i,row in enumerate(rows):
            arms = row["Bodies"]
            chosen = set([row["Selected"], *row["Votes"]]) - {""}
            assert all(len(set(v))==len(v) for v in arms.values())
            assert len(arms["multi"])==len(arms["splitMatched"])==len(arms["wholeMatched"])
            counts["requests"] += 1
            counts["emptyWalks"] += row["Empty"]
            counts["plural"] += len(chosen)>1
            counts["unbound"] += not chosen
            if i>=8 or n in ("01","02"):
                continue
            folder = study / ("activity-tree" if n in ("08","13") else "multi-parent")
            label = "fiction" if police else n
            gold = json.loads((folder/(label+".gold")).read_text())[i]
            need = set(gold[("early" if n=="fiction19" else "final") if police else "ids"])
            with ((study/"activity-tree" if police else folder)/(who+label+".tsv")).open() as f:
                owner = {r["key"]:r["topic"].split("/")[0] for r in csv.DictReader(f,delimiter="\t")}
            if not police:
                owner.update({"a"+str(int(k[1:])+1):v for k,v in owner.items()})
            assert set(arms["multiAll"]) <= set(owner)
            item = dict(ordinal=i+1, scopes=sorted(chosen), missing=sorted(need.difference(arms["multi"])),
                        recovered=sorted(need.difference(arms["tree"]).intersection(arms["multi"])),
                        onlyFull=sorted(need.difference(arms["multi"]).intersection(arms["multiAll"])),
                        neededParents=sorted({owner[k] for k in need}), messages=len(arms["multi"]))
            if need:
                group = n if police else "prior" if n in ("08","13") else "fresh"
                key = group+"/"+(who if police else panel)
                score = next(c for c in scores["Cases"][key] if c["ordinal"]==i+1)
                assert all(score[k]==len(need.intersection(v)) and score[k+"Volume"]==len(v) for k,v in arms.items())
                counts["atLeast90Percent"] += 10*len(arms["multi"])>=9*available
                counts["allAvailable"] += available
                counts["neededMultiple"] += len(item["neededParents"])>1
            cases.append(item)
        out[panel] = dict(audit=counts,probes=cases)
print(json.dumps(out,indent=2,sort_keys=True))
