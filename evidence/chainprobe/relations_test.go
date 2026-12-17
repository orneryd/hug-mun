package main

import (
	"github.com/orneryd/nornicdb/pkg/storage"
	"testing"
)

func TestEvidenceWithClaims(t *testing.T) {
	for _, tc := range []struct {
		kind  string
		valid bool
	}{
		{"CO_MORBID", true}, {"CO_MORBID|PRECEDES", true}, {"CO_MORBID|RESULTED_IN", true},
		{"CAUSED|CO_MORBID|PRECEDES|RESULTED_IN", true},
		{"CO_MORBID|CO_MORBID", false}, {"PRECEDES|CO_MORBID", false}, {"|PRECEDES", false}, {"CO_MORBID|UNKNOWN", false},
	} {
		t.Run(tc.kind, func(t *testing.T) {
			c := sample()
			c.Messages[0].Events[1].Relation = tc.kind
			mem := storage.NewMemoryEngine()
			defer mem.Close()
			g, err := ingest(t.Context(), storage.NewNamespacedEngine(mem, "typed"), c)
			if !tc.valid {
				if err == nil {
					t.Fatal("invalid relation set accepted")
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			a, err := g.read(t.Context(), "e1.0")
			if err != nil || a.To != tc.kind || a.From != "" || a.Next != "e1.7" {
				t.Fatalf("%+v %v", a, err)
			}
			b, err := g.read(t.Context(), "e1.7")
			if err != nil || b.From != tc.kind || b.To != "" || b.Previous != "e1.0" {
				t.Fatalf("%+v %v", b, err)
			}
		})
	}
}
