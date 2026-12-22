"""Recheck sealed deliveries after capture. Scores and diagnostics only."""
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
arms = ("dials","multi","splitMatched","protected","ranked","position","deeper","multiAll")
totals = defaultdict(Counter)
details = {}
for who in "AB":
    for n, group in [("06","fresh"),("09","fresh"),("07","previous"),("17","previous"),
                     ("08","prior"),("13","prior"),("01","legacy"),("02","legacy"),
                     ("fiction19","fiction19"),("fiction26","fiction26")]:
        panel = who+n
        rows = json.loads((data/(panel+".tree")).read_text())
        police = n.startswith("fiction")
        scope = "fiction" if police else "100K-"+n
        count = 13 if n=="fiction19" else len((data/(scope+".jsonl")).read_text().splitlines())
        folder = {"previous":"multi-parent","prior":"activity-tree","legacy":"dual-paths"}.get(group,"ranked-chains")
        gold = json.loads((study/folder/(("fiction" if police else n)+".gold")).read_text())
        if not police:
            original = json.loads((grade/(scope+".json")).read_text())
            ids = {str(k):v for k,v,_ in original["turns"]}
        with (study/("activity-tree" if police else folder)/(who+("fiction" if police else n)+".tsv")).open() as f:
            topic = {r["key"]:r["topic"] for r in csv.DictReader(f,delimiter="\t")}
        if not police:
            topic.update({"a"+str(int(k[1:])+1):v for k,v in topic.items()})
        for i,read in enumerate(rows):
            sets = {k:set(v) for k,v in read["Bodies"].items()}
            assert all(len(v)==len(sets[k]) for k,v in read["Bodies"].items())
            base, ranked, ends, deep = (sets[k] for k in ("protected","ranked","position","deeper"))
            assert base == sets["splitMatched"] | sets["dials"]
            assert sets["splitMatched"] <= deep and base <= (ranked & ends)
            assert len(ranked)==len(deep)==len(ends)
            assert Counter(topic[k] for k in ranked-base)==Counter(topic[k] for k in ends-base)
            if police:
                assert all(int(k[1:])<=count for s in sets.values() for k in s)
            all_reads = totals["all/"+who]
            all_reads["captures"]+=1
            all_reads["emptyWalks"]+=read["Empty"]
            all_reads["samePosition"]+=ranked==ends
            all_reads["nothingAdded"]+=ranked==base
            if group=="legacy" and i<8:
                continue
            if i<8:
                key = "early" if n=="fiction19" else "final" if police else "ids"
                need = set(gold[i][key])
                pop = group
                label = group
            else:
                pop = "replay" if group=="fresh" else "legacy" if group=="legacy" else group+"Replay"
                label = "beam"
                category,_,sources = original["questions"][i-8]
                if category=="abstention":
                    totals[label+"/"+who]["abstentions"]+=1
                    continue
                if sources == []:
                    assert not any(c["ordinal"]==i+1 for c in scores["Cases"][pop+"/"+panel])
                    totals[label+"/"+who]["unmapped"]+=1
                    continue
                need = {ids[k] for k in flatten(sources)}
            tally = totals[label+"/"+who]
            if not need:
                assert police and n=="fiction19"
                tally["unknown"]+=1
                tally["unknownCandidates"]+=len(ranked)
                continue
            cases = scores["Cases"][pop+"/"+(who if police else panel)]
            case = next(c for c in cases if c["ordinal"]==i+1)
            assert len(need)==case["need"]
            tally["cases"]+=1
            tally["required"]+=len(need)
            for a in arms:
                hits = len(sets[a]&need)
                assert case[a]==hits and case[a+"Volume"]==len(sets[a])
                tally[a+"Messages"]+=len(sets[a])
                tally[a+"Complete"]+=need<=sets[a]
                tally[a+"Hits"]+=hits
                tally[a+"Wins"]+=need<=ranked and not need<=sets[a]
                tally[a+"Losses"]+=need<=sets[a] and not need<=ranked
            tally["available"]+=count
            tally["nearFull"]+=len(ranked)*10>=9*count
            tally["distinctPosition"]+=ranked!=ends
            tally["addedInterior"]+=len((ranked-base-sets["multi"])&need)
            tally["missInside"]+=len((need-ranked)&sets["multiAll"])
            tally["missOutside"]+=len(need-ranked-sets["multiAll"])
            if i<8 or not (need<=ranked)==(need<=deep) or not (need<=ranked)==(need<=ends):
                details[f"{panel}/{i+1}"] = dict(required=len(need),messages=len(ranked),
                    viaSplit=sorted(need&sets["splitMatched"]), viaDials=sorted(need&(base-sets["splitMatched"])),
                    viaRank=sorted(need&(ranked-base)), missing=sorted(need-ranked),
                    positionMiss=sorted(need-ends), deeperMiss=sorted(need-deep))
print(json.dumps(dict(totals=totals,details=details),indent=2,sort_keys=True))
