MATCH (m:TraceReport)-[r:ATTRIBUTES]->(p:TraceReport)
WHERE m.uid = $incoming AND r.lo <= $position AND $position < r.hi
RETURN p.uid AS origin, r.lo AS lo, r.hi AS hi
