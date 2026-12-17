MATCH (:Thing {owner:$owner,item:$item})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track=$track AND h.issued <= $known AND (h.withdrawn IS NULL OR $known < h.withdrawn)
  AND s.starts <= $day AND (s.ends IS NULL OR $day < s.ends)
  AND c.recorded <= $known AND (c.retired IS NULL OR $known < c.retired)
RETURN c.value AS state, c.key AS evidence
