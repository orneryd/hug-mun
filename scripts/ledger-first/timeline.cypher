CALL db.index.fulltext.queryNodes('event_terms',$terms,{limit:160}) YIELD node,score
WHERE node.scope=$scope
WITH node,score ORDER BY score DESC,node.src,node.offset LIMIT $limit
RETURN node.src,node.offset,node.mode,node.actor,node.action,node.target,node.numbers
ORDER BY node.src,node.offset
