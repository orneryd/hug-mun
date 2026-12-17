MATCH (item:Item {scope:$scope})
WITH item, size([word IN $terms WHERE word IN item.words]) AS hits
WHERE hits > 0
WITH item, hits ORDER BY hits DESC, item.topic LIMIT 8
MATCH (item)-[r:STATUS]->(s:State)
RETURN r.starts AS sequence, r.source AS source, item.topic AS topic,
       s.name AS state, r.detail AS detail, r.ends AS until
ORDER BY sequence
