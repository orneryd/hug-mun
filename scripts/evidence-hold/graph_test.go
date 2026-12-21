package main

import (
	"github.com/orneryd/nornicdb/pkg/storage"
	"testing"
)

func TestHold(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	for _, when := range []bool{false, true} {
		a, b, c := field{Key: "status", Value: "started"}, field{Key: "status", Value: "paused"}, field{Key: "status", Value: "finished"}
		if when {
			a.Lo = "2026-04-01"
			a.Hi = "2026-04-04"
			b.Lo = "2026-04-03"
			b.Hi = "2026-04-05"
			c.Lo = "2026-04-04"
			c.Hi = "2026-04-06"
		}
		in := input{Scope: "example", Reports: []report{{"u1", "status started", []field{a}}, {"u3", "status repeated", []field{a}}, {"u5", "status paused", []field{b}}}, Questions: []question{{"status", []string{"u1"}}}}
		if when {
			in.Reports = append(in.Reports, report{"u7", "status finished", []field{c}})
		}
		votes := 0
		out := run(in, func(_, _, _, _ string) string { votes++; return "possible revision" })
		if votes != 1 || out["repeat"] != 1 {
			t.Fatal(out)
		}
		if when && (out["first"] != 2 || out["overlap"] != 1) || !when && (out["first"] != 1 || out["cardinality"] != 1) {
			t.Fatal(out)
		}
		row := out["answers"].([]props)[0]
		if len(row["pairs"].([][]string)) != 1 || row["reached"].(int) != len(in.Reports)-1 {
			t.Fatal(row)
		}
	}
}
func TestIsolated(t *testing.T) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	a := field{Key: "asset", Value: "blue"}
	g.ingest(input{Reports: []report{{"u1", "blue", []field{a}}}}, nil)
	if g.value("r-1", "CURRENT") != "blue" {
		t.Fatal("missing current")
	}
}
