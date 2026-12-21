package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/orneryd/nornicdb/experiments/evidence/graphrows"
	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
)

func TestWarm(t *testing.T) {
	if os.Getenv("ROW_TIMING") != "1" {
		t.Skip("separate serial measurement")
	}
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	file := os.Getenv("ROW_FIXTURE")
	var rows []sample
	var cases [][2]json.RawMessage
	data, err := os.ReadFile(file)
	require.NoError(t, err)
	require.NoError(t, json.Unmarshal(data, &rows))
	data, err = os.ReadFile(filepath.Join(filepath.Dir(file), "queries.json"))
	require.NoError(t, err)
	require.NoError(t, json.Unmarshal(data, &cases))
	ctx := t.Context()
	t0 := time.Now()
	m, err := graphrows.Open(os.Getenv("HGRN_IMAGE"))
	require.NoError(t, err)
	defer m.Close()
	fmt.Println("OPEN_MS", time.Since(t0).Milliseconds())
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := storage.NewNamespacedEngine(db, "demo")
	v := &view{query: cypher.NewStorageExecutor(g)}
	_, learned, err := importRows(ctx, g, v, rows)
	require.NoError(t, err)
	v.svc = search.NewService(g, 2, nil)
	defer v.svc.Close()
	v.svc.SetRelationshipFulltextProperties([]string{"content"})
	v.svc.EnableRelationshipSearch(nil)
	v.svc.StartRelationshipIndex()
	for repeat := -1; repeat < 3; repeat++ {
		for j := range cases {
			if repeat < 0 && j > 0 {
				break
			}
			i := (j + max(0, repeat)*5) % len(cases)
			var q string
			var want []string
			require.NoError(t, json.Unmarshal(cases[i][0], &q))
			require.NoError(t, json.Unmarshal(cases[i][1], &want))
			start := time.Now()
			result, err := m.Ask(ctx, v, q, learned)
			elapsed := time.Since(start)
			require.NoError(t, err)
			require.Len(t, result.Rows, len(want))
			for k, id := range want {
				require.Equal(t, "source-"+id, result.Rows[k][5])
			}
			fmt.Printf("ROW %d %d %d %d\n", repeat, i+1, len(want), elapsed.Microseconds())
		}
	}
}
