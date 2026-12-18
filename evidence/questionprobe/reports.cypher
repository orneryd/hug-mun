MATCH (p:Entity)-[:ASSERTS]->(a:Claim)
WHERE p.scope = $scope AND p.key IN $keys AND a.kind = $kind
 AND a.turn <= $known AND (a.until IS NULL OR $known < a.until)
RETURN p.key AS subject, a.source AS source, a.turn AS reported, a.pos AS position, a.val AS value
ORDER BY reported, position, subject, source
