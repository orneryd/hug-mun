MATCH (a:Observation)<-[x:PLACED]-(h:History)-[y:PLACED]->(b:Observation)
WHERE a.rid < b.rid
RETURN a.rid, b.rid, a.receipt, b.receipt, count(DISTINCT h.hid),
       min(x.tick - y.tick), max(x.tick - y.tick),
       count(DISTINCT x.vehicle), count(DISTINCT y.vehicle)
