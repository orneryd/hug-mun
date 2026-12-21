package main

import (
	"github.com/orneryd/nornicdb/pkg/storage"
	"slices"
	"testing"
)

// Receipt order opposes calendar order. Tied days share a bucket, a missing
// day supplies no evidence, and separate mentions retain their addresses.
func TestAxisBoundary(t *testing.T) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	reports := []report{{ID: "u1"}, {ID: "u3"}, {ID: "u5"}, {ID: "u7"}}
	g.ingest(input{Reports: reports}, func(_, _, _, _ string) string { t.Fatal("unexpected rejection"); return "" })
	episodes := g.buckets("EPISODE", []string{"early", "late"}, map[string][]stamp{
		"early": {{Source: "u1", Seq: 1}, {Source: "u3", Seq: 2}},
		"late":  {{Source: "u5", Seq: 3}, {Source: "u7", Seq: 4}},
	})
	days := g.buckets("DAY", []string{"2026-03-01", "2026-03-04"}, map[string][]stamp{
		"2026-03-01": {{Source: "u7", Seq: 4}, {Source: "u7", Seq: 5}},
		"2026-03-04": {{Source: "u1", Seq: 1}, {Source: "u3", Seq: 2}},
	})
	if !slices.Equal(episodes[0], []string{"u1", "u3"}) || !slices.Equal(episodes[1], []string{"u5", "u7"}) || !slices.Equal(days[0], []string{"u7", "u7"}) || !slices.Equal(days[1], []string{"u1", "u3"}) {
		t.Fatal("mixed clocks", episodes, days)
	}
	require(len(g.buckets("EMPTY", nil, nil)) == 0)
}
