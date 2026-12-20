MATCH (a:Placement)<-[:INCLUDES]-(h:PossibleTrip)-[:INCLUDES]->(b:Placement)
WHERE h.cut = $cut AND a.number < b.number
RETURN a.number, b.number, count(h),
       min(CASE WHEN a.vehicle = b.vehicle THEN 1 ELSE 0 END),
       max(CASE WHEN a.vehicle = b.vehicle THEN 1 ELSE 0 END),
       min(a.minute - b.minute), max(a.minute - b.minute)
