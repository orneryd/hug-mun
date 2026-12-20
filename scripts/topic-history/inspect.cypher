MATCH (r:Report)-[:STATES]->(c:ReportedClaim)-[:INPUT_TO]->(h:Scenario)-[:EVALUATED_UNDER]->(d:ConditionalResult)
WHERE r.rid = $source AND h.target = $source AND h.asOf <= $cut AND r.received <= $cut
RETURN r.received, c.earliest, c.latest, h.shiftMinutes, h.synthetic,
       d.policy, d.alternatives, d.proposedVehicle, d.status
