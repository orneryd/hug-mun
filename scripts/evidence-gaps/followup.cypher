MATCH (r:Report)-[p:POSSIBLE_IN]->(h:History)
WHERE r.received <= $cut AND h.knownAt <= $cut
  AND r.rid = $source AND p.minute = $minute
RETURN h.hid, p.vehicle, r.received, r.body
