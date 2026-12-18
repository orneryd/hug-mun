package main

import (
	"bytes"
	"encoding/json"
	"reflect"
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

func TestEntityFirst(t *testing.T) {
	sampleData := sample()
	c := corpus{Scope: "s", Messages: sampleData.Messages[:4], Reports: sampleData.Changes[:4]}
	for i, n := range []int64{1, 2, 4, 3} {
		c.Reports[i].Recorded = n
		c.Messages[i].Events[0].Occurred = "bike"
	}
	c.Messages[0].Events[1].Occurred = "lamp"
	c.Entities = []entity{{"bike", "bicycle", []float32{1, 0}}, {"lamp", "lighting", []float32{0, 1}}}
	c.Queries = []lookup{{"bicycle", []float32{1, 0}}}
	var in, out bytes.Buffer
	json.NewEncoder(&in).Encode(c)
	if err := run(t.Context(), &in, &out); err != nil {
		t.Fatal(err)
	}
	var got []selection
	if err := json.NewDecoder(&out).Decode(&got); err != nil {
		t.Fatal(err)
	}
	if len(got) != 1 || len(got[0].Hybrid) == 0 || got[0].Hybrid[0][0] != "bike" || got[0].Lexical[0] != "bike" || got[0].Dense[0] != "bike" {
		t.Fatal(out.String())
	}
	want := map[string][]string{"status": {"e2.0", "e4.0", "e1.0"}, "report": {"e4.0", "e3.0", "e2.0", "e1.0"}}
	if !reflect.DeepEqual(got[0].Paths["bike"], want) {
		t.Fatal(out.String())
	}
}

func TestEntityLimitsAndIsolation(t *testing.T) {
	makeData := func() corpus {
		c := corpus{Scope: "test", Entities: []entity{{"a", "bicycle", []float32{1, 0}}}, Queries: []lookup{{"bicycle", []float32{1, 0}}}}
		for turn := 1; turn <= 6; turn++ {
			c.Messages = append(c.Messages, message{Turn: turn, Events: []mention{{Stop: 1, Quote: "a", Occurred: "a"}}})
		}
		return c
	}
	runOne := func(c corpus) (bytes.Buffer, error) {
		var in, out bytes.Buffer
		if err := json.NewEncoder(&in).Encode(c); err != nil {
			t.Fatal(err)
		}
		err := run(t.Context(), &in, &out)
		return out, err
	}
	out, err := runOne(makeData())
	if err != nil {
		t.Fatal(err)
	}
	var rows []selection
	if err := json.Unmarshal(out.Bytes(), &rows); err != nil || len(rows) != 1 || !reflect.DeepEqual(rows[0].Paths["a"]["report"], []string{"e6.0", "e5.0", "e4.0", "e3.0"}) {
		t.Fatal(err, out.String())
	}
	for i, edit := range []func(*corpus){
		func(c *corpus) { c.Entities = nil },
		func(c *corpus) { c.Queries = nil },
		func(c *corpus) { c.Changes = sample().Changes },
		func(c *corpus) { c.Messages[0].Events[0].Occurred = "" },
		func(c *corpus) { c.Messages[0].Events[0].Occurred = "b" },
		func(c *corpus) { c.Entities = append(c.Entities, c.Entities[0]) },
		func(c *corpus) { c.Entities[0].Text = "" },
		func(c *corpus) { c.Entities[0].ID = "unseen" },
		func(c *corpus) { c.Queries[0].Vec = []float32{0} },
		func(c *corpus) { c.Reports = sample().Changes },
		func(c *corpus) {
			c.Reports = sample().Changes[:1]
			c.Reports[0].Subject = "a"
			c.Reports[0].Field = "report"
		},
		func(c *corpus) {
			c.Reports = sample().Changes[:1]
			c.Reports[0].Subject = "a"
			c.Reports[0].Recorded = 2
		},
	} {
		c := makeData()
		edit(&c)
		out, err := runOne(c)
		if err == nil || out.Len() != 0 {
			t.Fatal(i, err, out.String())
		}
	}
}

func TestCurrentSourceRejectsMissingOrForkedVersion(t *testing.T) {
	ctx := t.Context()
	mem := storage.NewMemoryEngine()
	defer mem.Close()
	g, err := ingest(ctx, storage.NewNamespacedEngine(mem, "chain"), sample())
	if err != nil {
		t.Fatal(err)
	}
	g.node("s/test", "Slot", map[string]any{})
	if err := g.flush(ctx); err != nil {
		t.Fatal(err)
	}
	if _, err := g.currentSource(ctx, "s/test"); err == nil {
		t.Fatal("slot without a claim")
	}
	for _, pos := range []string{"e1.0", "e2.0"} {
		g.node("v/"+pos, "Claim", map[string]any{})
		g.link("s/test", "VERSION", "v/"+pos)
		g.link("v/"+pos, "ASSERTED_IN", pos)
	}
	if err := g.flush(ctx); err != nil {
		t.Fatal(err)
	}
	if _, err := g.currentSource(ctx, "s/test"); err == nil {
		t.Fatal("competing active versions")
	}
}
