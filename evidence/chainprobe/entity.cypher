CALL db.retrieve({
 query:$query, embedding:$embedding, types:['Entity'], filters:{scope:$scope},
 limit:24, candidateTarget:96, adaptiveOverfetch:false, rrfK:60,
 vectorWeight:1.0, bm25Weight:1.0, minSimilarity:0.0, minRRFScore:0.0,
 failClosed:true, fallbackEnabled:false, rerankEnabled:false
})
YIELD node, score, search_method, vector_rank, bm25_rank, fallback_triggered
RETURN node.key, score, search_method, vector_rank, bm25_rank, fallback_triggered
ORDER BY score DESC, node.key
