UNWIND $keys AS k
MATCH (o:Observation {id:k})
WHERE o.scope=$scope
RETURN o.src,o.offset,o.quote ORDER BY o.src,o.offset
