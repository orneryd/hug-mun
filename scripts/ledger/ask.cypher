CALL db.retrieve({
  query: $query, embedding: $embedding, types: ['Item'], filters: {scope: $scope},
  limit: 8, candidateTarget: 40, rrfK: 60, vectorWeight: 1.0, bm25Weight: 1.0,
  minSimilarity: 0.0, minRRFScore: 0.0, failClosed: true,
  fallbackEnabled: false, rerankEnabled: false
})
YIELD node, score, search_method, vector_rank, bm25_rank, fallback_triggered
WITH node AS item, score, search_method, vector_rank, bm25_rank, fallback_triggered
MATCH (item)-[r:STATUS]->(s:State)
WITH r.starts AS sequence, r.detail AS passage ORDER BY sequence
WITH collect(passage) AS passages
WITH substring(apoc.text.join(passages, '\n'), 0, 20000) AS context
CALL db.infer({
  prompt: $instruction + context + $question,
  max_tokens: 384, temperature: 0.0
})
YIELD text
RETURN text
