// Package timevector tests a hand-built topic and clock in one shared index.
package timevector

import (
	"math"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
)

// Topic axes are bicycle and unrelated. The clock repeats after 28 days.
func vector(bike bool, day int) []float32 {
	angle := 2 * math.Pi * float64(day%28) / 28
	v := []float32{1, 0, float32(math.Cos(angle)), float32(math.Sin(angle))}
	if !bike {
		v[0], v[1] = 0, 1
	}
	return v
}

func TestMoveAnchor(t *testing.T) {
	ctx := t.Context()
	db := storage.NewMemoryEngine()
	defer db.Close()
	store := storage.NewNamespacedEngine(db, "probe")
	for _, r := range []struct {
		key, object   string
		day, reported int
	}{
		{"old", "red", 5, 5},
		{"before", "red", 13, 13},
		{"after", "red", 15, 15},
		{"late", "red", 14, 20},
		{"other", "blue", 14, 14},
		{"unrelated", "sofa", 14, 14},
	} {
		_, err := store.CreateNode(ctx, &storage.Node{
			ID: storage.NodeID(r.key), Labels: []string{"Observation"},
			Properties:      map[string]any{"key": r.key, "object": r.object, "day": int64(r.day), "reported": int64(r.reported)},
			ChunkEmbeddings: [][]float32{vector(r.object != "sofa", r.day)},
		})
		require.NoError(t, err)
	}
	svc := search.NewService(store, 4, nil)
	defer svc.Close()
	require.NoError(t, svc.BuildIndexes(ctx))
	exec := cypher.NewStorageExecutor(store)
	exec.SetSearchService(svc)
	anchor := vector(true, 14)
	require.Equal(t, anchor, vector(true, 42))
	// No lexical match. Read vector ranks, not reciprocal rank scores.
	run := func(where string, limit int) map[string]int {
		req := map[string]any{"types": []any{"Observation"}, "query": "zzqq", "embedding": anchor, "limit": int64(limit), "fallbackEnabled": false, "minSimilarity": 0.0}
		if where != "" {
			req["where"] = where
		}
		res, err := exec.Execute(ctx, "CALL db.retrieve($request) YIELD node, vector_rank RETURN node.key, vector_rank", map[string]any{"request": req})
		require.NoError(t, err)
		t.Logf("%q %v", where, res.Rows)
		ranks := map[string]int{}
		for _, row := range res.Rows {
			k := row[0].(string)
			ranks[k] = row[1].(int)
			require.Positive(t, ranks[k])
		}
		return ranks
	}
	all := run("", 6)
	require.Len(t, all, 6)
	for _, near := range []string{"before", "after"} {
		require.Less(t, all["late"], all[near])
		require.Less(t, all["other"], all[near])
		require.Less(t, all[near], all["old"])
		require.Less(t, all[near], all["unrelated"])
	}
	require.InDelta(t, vector(true, 13)[2], vector(true, 15)[2], 1e-6)
	const known = "node.object = 'red' AND node.reported <= 15"
	for predicate, want := range map[string]string{
		known + " AND node.day < 14":                                    "before",
		known + " AND node.day > 14":                                    "after",
		"node.object = 'red' AND node.reported <= 20 AND node.day = 14": "late",
	} {
		got := run(predicate, 1)
		require.Len(t, got, 1)
		require.Contains(t, got, want)
	}
	require.Empty(t, run(known+" AND node.day = 14", 1))
}
