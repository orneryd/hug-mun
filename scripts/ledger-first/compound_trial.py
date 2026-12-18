"""Extend the same view before selection. Never use grades for ranking."""

import sys
from collections import Counter
from pathlib import Path

from assertion_trial import read_index
from assertion_walk import evaluate,insert
from axes_trial import excerpt
from clauses import LIMIT,csv_rows
from endpoint_refs import fragments
from history_audit import audit
from history_trial import match
from independent_gate import accepts
from measure import save,sha
from neighbor_trial import proof
from reader import load,digest
from referent_trial import bind
from request_audit import compare
from resolve_audit import labels

ARMS=["history","explicit","inherit"]


def expand(index,candidates,arm,packet,scope,name,stats):
    view={t:list(xs) for t,xs in index.items()}
    for raw in candidates:
        if arm=="history" or raw["inherited"] and arm=="explicit":
            continue
        t=raw["turn"]
        reported=excerpt(packet,t)
        present=all(q in reported for _,q in raw["sources"])
        overlaps=any(x["lo"]<raw["hi"] and raw["lo"]<x["hi"] for x in index.get(t,[]))
        stats.append({"name":name,"scope":scope,"arm":arm,"key":raw["key"],"turn":t,
            "implicit":int(raw["inherited"]),"overlap":int(overlaps),"visible":int(present),
            "added":int(not overlaps and present)})
        if present and not overlaps:
            view.setdefault(t,[]).append(raw|{"terms":set(raw["terms"]),"keys":{tuple(a) for a in raw["keys"]}})
    return view


def query(scope,refs,sides,index,item):
    text=item["evidence"]
    out={"parsed":int(bool(refs)),"a":"","b":"","turn_a":"","turn_b":"","days":"","direct":0,
         "chars":len(text),"packet":digest(text)}
    if not refs:
        return out,None
    c,picks=match(scope,refs,sides,index)
    for key,(info,x) in zip("ab",picks,strict=True):
        if accepts(info):
            out[key]=x["key"]
            out["turn_"+key]=x["turn"]
    days=evaluate(c)
    if days:
        out["days"]=days
        visible=all(q in excerpt(text,t) for _,x in picks for t,q in x.get("support",[]))
        out["direct"]=int(visible and insert(item,picks,days)!=item)
    return out,c


def search(prior,prev,lab,notes):
    hashes={r["path"]:r["sha256"] for r in csv_rows(notes.parent/"temporal-independent/hashes.csv")}
    for file in ("ranks.json","split/packets.json"):
        assert sha(prev/file)==hashes[file]
    ranks=load(prev/"ranks.json")
    packets=load(prev/"split/packets.json")
    old={r["name"]:r for r in csv_rows(lab/"decisions.csv") if r["arm"]=="history"}
    hashes={r["scope"]:r["sha"] for r in csv_rows(notes/"inventory.csv")}
    stored={r["scope"]:r["sha"] for r in csv_rows(lab/"inventory.csv")}
    rows,tests,stats=[],[],[]
    for inv in csv_rows(prior/"inventory.csv"):
        scope=inv["scope"]
        folder=lab/"store"/(scope+".json")
        extra=lab/"actions"/folder.name
        assert sha(folder)==stored[scope] and sha(extra)==hashes[scope]
        state=load(folder)
        assert not state["states"]
        index=bind(read_index(prior,inv),state["registries"]["abstract"],True)
        candidates=load(extra)["candidates"]
        for j in (1,2):
            name=f"{scope}-{j}"
            item=packets[name]
            text=item["evidence"]
            assert len(text)<=LIMIT
            refs=fragments(item["question"])
            sides=[ranks[name+k]["rrf"] for k in "AB"] if refs else []
            for arm in ARMS:
                view=expand(index,candidates,arm,text,scope,name,stats)
                result,c=query(scope,refs,sides,view,item)
                row={"name":name,"arm":arm,**result}
                if arm=="history":
                    assert {k:str(v) for k,v in row.items()}==old[name]
                if c:
                    tests.append(c)
                rows.append(row)
    assert len(rows)==600 and len(tests)==498 and proof("AssertionWalk",tests)==[evaluate(c) for c in tests]
    save(lab/"choices.csv",rows)
    save(notes/"projection.csv",stats)
    print("projections",Counter((x["implicit"],x["overlap"],x["visible"]) for x in stats if x["arm"]=="inherit"))
    for arm in ARMS:
        changed=[r["name"] for r in rows if r["arm"]==arm and any(str(r[k])!=old[r["name"]][k] for k in ("a","b","days","direct"))]
        print(arm,"changed",changed)


def grade(lab,prev,last,base,overlay,notes):
    dest=lab/"panel"/"reference"
    dest.mkdir(parents=True,exist_ok=True)
    previous=dest.parent/"temporal-referents"
    if not previous.exists():
        previous.symlink_to(notes.parent/"temporal-referents",target_is_directory=True)
    audit(lab,prev,last,base,overlay,dest)
    old={r["name"]:r for r in csv_rows(dest/"credit.csv") if r["arm"]=="history"}
    frozen={r["name"]:r for r in csv_rows(notes.parent/"temporal-provenance/speaker-credit.csv") if r["arm"]=="speaker"}
    assert {k:v|{"arm":"speaker"} for k,v in old.items()}==frozen
    gold={name:g for name,_,_,g in labels(base)}
    rows=[]
    for r in csv_rows(lab/"choices.csv"):
        n=r["name"]
        orig=old[n]
        assert r["packet"]==orig["packet"]
        if r["direct"]!=orig["direct"] or (r["direct"]=="1" and r["days"]!=orig["days"]):
            raise ValueError("Different answer requires a separate grade")
        g=gold[n]
        out=orig|r
        for j,k in enumerate("ab"):
            t=r["turn_"+k]
            out["hit_"+k]=int(bool(t) and int(t) in g[j]) if g else ""
        out["source_hits"]=out["hit_a"]+out["hit_b"] if g else ""
        for measure in ("original","corrected"):
            if out["source_hits"]!=2 or not r["days"]:
                out[measure+"_pair"]=0
            else:
                assert orig["source_hits"]=="2" and r["days"]==orig["days"]
        rows.append(out)
    compare(rows,["original","corrected","original_pair","corrected_pair","source_hits"],notes,
            "scores.csv",ARMS,[("history","explicit"),("explicit","inherit"),("history","inherit")])
    save(notes/"credit.csv",rows)


if __name__=="__main__":
    {"search":search,"grade":grade}[sys.argv[1]](*map(Path,sys.argv[2:]))
