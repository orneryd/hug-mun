MATCH (p:Entity)-[:ASSERTS]->(a:Claim)
WHERE p.scope = $scope AND p.key IN $keys AND a.kind = $kind
 AND a.turn <= $known AND (a.until IS NULL OR $known < a.until) AND a.day <= $day
RETURN p.key AS subject, a.source AS source, a.day AS effective, a.turn AS reported, a.val AS value
ORDER BY effective, reported, subject, source
