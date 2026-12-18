MATCH (p:Entity)-[:ASSERTS]->(a:Claim)
WHERE p.scope = $scope AND p.key IN $keys AND a.kind = $kind
 AND a.turn <= $known AND (a.until IS NULL OR $known < a.until)
RETURN count(DISTINCT a.turn) AS turns
