"""Exploratory audit of already captured NornicDB ranks. No new search or score."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import runpy
import sys

data, grade = map(Path, sys.argv[1:])
study = Path(__file__).resolve().parents[2] / "notes/ai-generated"
flatten = runpy.run_path(str(Path(__file__).resolve().parents[1]/"activity-tree/audit.py"))["flatten"]
scores = json.loads((data/"tree.json").read_text())
result = {}
for who in "AB":
    tally = Counter()
    categories = defaultdict(Counter)
    sizes = defaultdict(Counter)
    for group, nums, folder in [("replay", ("06","09"),"ranked-chains"),
                                ("previousReplay",("07","17"),"multi-parent"),
                                ("priorReplay",("08","13"),"activity-tree"),
                                ("legacy",("01","02"),"dual-paths")]:
        for n in nums:
            panel=who+n
            source=json.loads((grade/("100K-"+n+".json")).read_text())
            ids={str(k):v for k,v,_ in source["turns"]}
            with (study/folder/(panel+".tsv")).open() as f:
                child={r["key"]:r["topic"] for r in csv.DictReader(f,delimiter="\t")}
            with (study/"activity-tree/legacy.tsv").open() as f:
                legacy={c:p for m,c,p in csv.reader(f,delimiter="\t") if m==panel}
            parent={k:legacy[c] if legacy else c.split("/")[0] for k,c in child.items()}
            roots={k:k for k in child}
            roots.update({"a"+str(int(k[1:])+1):k for k in child})
            records=json.loads((data/(panel+".tree")).read_text())
            plans=json.loads((data/("100K-"+n+".dials")).read_text())
            # Last calls in each plan are full-history hybrid orders.
            orders={}
            with (data/(panel+".trace")).open() as f:
                for line in f:
                    if "CALL db.retrieve" not in line:
                        continue
                    event=json.loads(line)
                    req=event["params"]["request"]
                    if req["limit"]==len(child) and "guided" not in req:
                        rank=[r[0] for r in event["rows"]]
                        assert len(rank)==len(child) and set(rank)==set(child)
                        assert orders.setdefault(req["query"],rank)==rank
            if panel=="B09":
                q=plans[6]
                result["deferral"] = dict(wholeRank=orders[q["question"]].index("u21")+1,
                    phraseRanks=[orders[p].index("u21")+1 for p in q["parts"]],
                    winners=records[6]["Votes"])
            for case in scores["Cases"][group+"/"+panel]:
                i=case["ordinal"]-1
                read=records[i]
                chosen=set([read["Selected"],*read["Votes"]])-{""}
                need={ids[k] for k in flatten(source["questions"][i-8][2])}
                missing=need-set(read["Bodies"]["ranked"])
                category=source["questions"][i-8][0]
                size="1" if len(need)==1 else "2-3" if len(need)<4 else "4+"
                for summary in (categories[category],sizes[size]):
                    summary["questions"]+=1
                    summary["required"]+=len(need)
                    summary["misses"]+=len(missing)
                    for arm in ("ranked","protected","deeper","position","multiAll"):
                        summary[arm]+=need<=set(read["Bodies"][arm])
                tally["questions"]+=1
                if not missing:
                    continue
                tally["incomplete"]+=1
                reasons=set()
                for key in missing:
                    root=roots[key]
                    if parent[root] not in chosen:
                        reason="outside"
                        if parent[root]=="-":
                            tally["unassigned"]+=1
                    else:
                        reason="inside"
                        ranks=[1+sum(child[k]==child[root] for k in orders[p][:orders[p].index(root)])
                               for p in plans[i]["parts"]]
                        assert min(ranks)>1
                        bucket="second" if min(ranks)==2 else "third" if min(ranks)==3 else "fourthOrWorse"
                        tally[bucket]+=1
                        if root in read["Bodies"]["multi"]:
                            tally["inEarlierBoundary"]+=1
                    reasons.add(reason)
                    tally[reason]+=1
                    categories[category][reason]+=1
                tally["mixedQuestions" if len(reasons)>1 else reason+"OnlyQuestions"]+=1
    result[who]=dict(tally=tally, categories=categories, byCitationCount=sizes)
print(json.dumps(result,indent=2,sort_keys=True))
