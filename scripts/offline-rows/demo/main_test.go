package main

import (
	"encoding/json"
	"os"
	"reflect"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
)

func TestIngest(t *testing.T) {
	data, err := os.ReadFile(os.Getenv("ROW_FIXTURE"))
	require.NoError(t, err)
	var rows []sample
	require.NoError(t, json.Unmarshal(data, &rows))
	ctx := t.Context()
	fit := func(rows []sample) []float64 {
		base := storage.NewMemoryEngine()
		defer base.Close()
		g := storage.NewNamespacedEngine(base, "demo")
		fixed, trained, err := importRows(ctx, g, &view{query: cypher.NewStorageExecutor(g)}, rows)
		require.NoError(t, err)
		require.Equal(t, fixed.Attention[:12], trained.Attention[:12])
		require.NotEqual(t, fixed.Attention[12:], trained.Attention[12:])
		ep := storage.EdgeEndpointID
		chain, err := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: ep("r02"), Direction: storage.AdjacentOutgoing, Types: []string{"PRECEDES"}})
		require.NoError(t, err)
		require.Len(t, chain, 1)
		require.Equal(t, ep("r03"), chain[0].EndNode)
		for _, tc := range []struct {
			old  string
			kind any
		}{{"sr01", storage.ConstraintCardinality}, {"r01", storage.ConstraintTemporal}} {
			e, err := g.GetEdge(ctx, storage.EdgeID(tc.old))
			require.NoError(t, err)
			clone := *e
			clone.ID = storage.EdgeID("rejected-" + tc.old)
			err = g.CreateEdge(ctx, &clone)
			var violation *storage.ConstraintViolationError
			require.ErrorAs(t, err, &violation)
			require.Equal(t, tc.kind, violation.Type)
			_, err = g.GetEdge(ctx, clone.ID)
			require.ErrorIs(t, err, storage.ErrNotFound)
		}
		return trained.Attention
	}
	original := fit(rows)
	rows[11].Actor = "Different planned actor"
	require.Equal(t, original, fit(rows))
	rows[0].Actor = "Distinct verified actor"
	require.False(t, reflect.DeepEqual(original, fit(rows)))
}
