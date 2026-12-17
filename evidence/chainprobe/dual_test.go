package main

import (
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

func TestDual(t *testing.T) {
	for _, kind := range []string{"ATTEMPTED", "RESULTED_IN", "CAUSED", "UNRELATED", ""} {
		t.Run(kind, func(t *testing.T) {
			c := sample()
			c.Messages[0].Events[0].Occurred = "x"
			c.Messages[2].Events[0].Occurred = "x"
			c.Messages[0].Events[1].Relation = kind
			if kind == "" {
				c.Messages[1].Events[0].Relation = "CAUSED"
			}
			mem := storage.NewMemoryEngine()
			defer mem.Close()
			g, err := ingest(t.Context(), storage.NewNamespacedEngine(mem, "dual"), c)
			if kind == "UNRELATED" || kind == "" {
				if err == nil {
					t.Fatal("invalid link accepted")
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			a, err := g.read(t.Context(), "e1.0")
			if err != nil || a.To != kind || a.Next != "e1.7" || a.Later != "e2.0" || a.OccurredAfter != "e3.0" {
				t.Fatalf("%+v %v", a, err)
			}
			b, err := g.read(t.Context(), "e1.7")
			if err != nil || b.From != kind || b.Previous != "e1.0" || b.OccurredBefore != "" {
				t.Fatalf("%+v %v", b, err)
			}
			d, err := g.read(t.Context(), "e3.0")
			if err != nil || d.OccurredBefore != "e1.0" || d.Earlier != "e2.0" {
				t.Fatalf("%+v %v", d, err)
			}
		})
	}
}
