MATCH (s:Slot)-[:VERSION]->(v:Claim)-[:ASSERTED_IN]->(e:Observation)-[:SUPPORTED_BY]->(c:Clause)
WHERE s.scope=$scope AND s.subject=$subject AND s.field=$field
  AND s.since <= $day AND v.recorded <= $known
  AND (v.retired IS NULL OR $known < v.retired)
RETURN s.since AS effective, v.value AS state, v.key AS claim, c.quote AS evidence
ORDER BY effective DESC LIMIT 1
