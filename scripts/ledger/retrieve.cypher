CALL db.retrieve({
  query: $query, embedding: $embedding, types: ['Item'], filters: {scope: $scope},
  limit: 8, candidateTarget: 40, rrfK: 60, vectorWeight: 1.0, bm25Weight: 1.0,
  minSimilarity: 0.0, minRRFScore: 0.0, failClosed: true,
  fallbackEnabled: false, rerankEnabled: false
})
YIELD node, score, search_method, vector_rank, bm25_rank, fallback_triggered
WITH node AS item, score, search_method, vector_rank, bm25_rank, fallback_triggered
MATCH (item)-[r:STATUS]->(s:State)
RETURN r.starts AS sequence, r.source AS source, item.topic AS topic,
       s.name AS state, r.detail AS detail, r.ends AS until,
       score, search_method, vector_rank, bm25_rank, fallback_triggered
ORDER BY sequence
