CALL db.retrieve({
 query:$query, embedding:$embedding, types:['Event'], filters:{scope:$scope},
 limit:160, candidateTarget:320, rrfK:60, vectorWeight:1.0, bm25Weight:1.0,
 minSimilarity:0.0, minRRFScore:0.0, failClosed:true,
 fallbackEnabled:false, rerankEnabled:false
})
YIELD node, score, search_method, vector_rank, bm25_rank, fallback_triggered
WITH node AS item, score, search_method, vector_rank, bm25_rank, fallback_triggered
MATCH (item)-[r:STATUS]->(s:State)
RETURN item.pos AS sequence, r.prior AS previous, r.lo AS lo, r.hi AS hi, s.name AS kind,
 score, search_method, vector_rank, bm25_rank, fallback_triggered
ORDER BY score DESC, sequence ASC
