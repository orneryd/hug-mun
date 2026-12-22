"""Exploratory set overlap of sealed returns. No new retrieval or change to a grade."""
import json
from collections import Counter
from pathlib import Path
import runpy
import sys

data, grades = map(Path,sys.argv[1:])
scores = json.loads((data/"tree.json").read_text())
flatten = runpy.run_path(str(Path(__file__).resolve().parents[1]/"activity-tree/audit.py"))["flatten"]
summary = {}
for who in "AB":
    total = Counter()
    for n,group in (("07","replay"),("17","replay"),("08","priorReplay"),("13","priorReplay"),
                    ("01","legacy"),("02","legacy")):
        panel = who+n
        rows = json.loads((data/(panel+".tree")).read_text())
        original = json.loads((grades/("100K-"+n+".json")).read_text())
        ids = {str(k):v for k,v,_ in original["turns"]}
        for case in scores["Cases"][group+"/"+panel]:
            i = case["ordinal"]-1
            arms = rows[i]["Bodies"]
            need = {ids[k] for k in flatten(original["questions"][i-8][2])}
            assert len(need)==case["need"]
            graph,split = map(set,(arms["multi"],arms["splitMatched"]))
            assert len(graph)==len(split)
            assert len(need & graph)==case["multi"] and len(need & split)==case["splitMatched"]
            total["questions"] += 1
            total["required"] += len(need)
            for arm in ("tree","multi","multiAll","splitMatched","six","dials","wholeMatched","all"):
                x=set(arms[arm])
                total[arm+"Complete"] += need<=x
                total[arm+"Citations"] += len(need&x)
                total[arm+"Messages"] += len(x)
            total["bothComplete"] += need<=graph and need<=split
            total["graphOnlyComplete"] += need<=graph and not need<=split
            total["splitOnlyComplete"] += need<=split and not need<=graph
            total["neitherComplete"] += not need<=graph and not need<=split
            total["combinedComplete"] += need <= (graph|split)
            total["combinedCitations"] += len(need & (graph|split))
            total["combinedMessages"] += len(graph|split)
            total["graphOnlyCitations"] += len(need & (graph-split))
            total["splitOnlyCitations"] += len(need & (split-graph))
            total["insideSelectedButSkipped"] += len((need-graph) & set(arms["multiAll"]))
            total["outsideSelected"] += len(need - set(arms["multiAll"]))
    summary[who] = total
print(json.dumps(summary,indent=2,sort_keys=True))
