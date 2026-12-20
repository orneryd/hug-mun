package main

import (
	"context"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/storage"
	"testing"
	"time"
)

func TestUnguidedHitCannotReplaceAValidatedLink(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	r := request{Query: "bicycle repair", Vector: []float32{1, 0, 0}, Reports: []report{
		{"old", "bicycle repair at the workshop", 1, []float32{1, 0.1, 0}},
		{"extra", "bicycle repair", 2, []float32{1, 0, 0}},
		{"new", "bicycle repair was postponed", 3, []float32{1, 0.2, 0}},
	}, Cut: 3, Links: [][2]string{{"new", "old"}}}
	got := run(r)
	if got.Checked != 2 || len(got.Joint) < 2 || got.Joint[0] != "new" || got.Joint[1] != "old" || len(got.Recent) != 0 {
		t.Fatalf("%+v", got)
	}
	r.Links = nil
	if miss := run(r); miss.Checked != 0 || len(miss.Joint) != 0 || len(miss.Flat) != 3 {
		t.Fatalf("%+v", miss)
	}
}

func TestSourceBinding(t *testing.T) {
	if annotations("no value", nil) != nil {
		t.Fatal("unexpected annotation")
	}
	good := measure{Start: 2, End: 5, Raw: "€25", Unit: "EUR", Value: "25"}
	if annotations("🚲 €25", []measure{good})["proposedMeasurements"] == nil {
		t.Fatal("missing value")
	}
	for _, alter := range []func(*measure){
		func(m *measure) { m.Start = -1 }, func(m *measure) { m.End = 2 }, func(m *measure) { m.End = 7 },
		func(m *measure) { m.Raw = "€26" }, func(m *measure) { m.Unit = "" }, func(m *measure) { m.Value = "" },
	} {
		func() {
			defer func() {
				if recover() != "invalid graph or result" {
					t.Fatal("expected rejected annotation")
				}
			}()
			v := good
			alter(&v)
			annotations("🚲 €25", []measure{v})
		}()
	}
}

func TestFirstPair(t *testing.T) {
	ctx := context.Background()
	owner := storage.NewMemoryEngine()
	defer owner.Close()
	g := storage.NewNamespacedEngine(owner, "blind")
	for _, id := range []string{"a", "b", "c", "body"} {
		_, err := g.CreateNode(ctx, &storage.Node{ID: storage.NodeID(id), Labels: []string{"Report"}})
		must(err)
	}
	for _, id := range []string{"a", "b", "c"} {
		must(g.CreateEdge(ctx, &storage.Edge{ID: storage.EdgeID("claim-" + id), Type: "ASSERTS", StartNode: storage.NodeID(id), EndNode: "body"}))
	}
	add := func(from string) {
		l := edgelink.Link{ID: storage.EdgeID("path-" + from), Type: "CANDIDATE", From: storage.EdgeID("claim-" + from), To: "claim-a", Properties: props{"validFrom": instant(2), "validTo": instant(4)}}
		must(l.Create(ctx, g))
	}
	read := func(seed string, cut int) []string {
		at, err := time.Parse(time.RFC3339, instant(cut))
		must(err)
		return firstPair(ctx, g, []string{seed}, at)
	}
	add("b")
	for _, seed := range []string{"a", "b"} {
		if got := read(seed, 2); len(got) != 2 || got[0] != "b" || got[1] != "a" {
			t.Fatalf("seed %s returned %v", seed, got)
		}
	}
	if read("c", 2) != nil || read("a", 1) != nil || read("b", 4) != nil {
		t.Fatal("invalid path")
	}
	add("c")
	if read("a", 3) != nil {
		t.Fatal("competing paths")
	}
}

func TestActivityEvidence(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	r := request{Query: "bike repair", Vector: []float32{1, 0, 0}, Cut: 2, ExpandFirst: true, Reports: []report{
		{"x", "bike repair", 1, []float32{1, 0, 0}},
		{"y", "bike repair took 2 hours", 2, []float32{1, 0, 0}},
	}, Links: [][2]string{{"y", "x"}}, Evidence: map[string][]measure{"y": {{Start: 17, End: 24, Raw: "2 hours", Unit: "s@3600", Value: "2", Activity: []string{"repair"}, Qualified: true}}}}
	got := run(r)
	if len(got.Expanded) != 2 || got.Expanded[0] != "y" || got.Expanded[1] != "x" {
		t.Fatalf("%+v", got)
	}
}

func TestReadProjectedShortlist(t *testing.T) {
	v := []float32{1}
	r := request{Vector: v, Cut: 5, LinksOnly: true, Reports: []report{
		{"a", "arrived", 1, v}, {"b", "left", 2, v}, {"c", "revised", 3, v}, {"d", "scheduled", 4, v}, {"e", "proposed", 5, v},
	}, Links: [][2]string{{"b", "a"}, {"c", "a"}, {"e", "d"}}}
	got := run(r)
	if len(got.Live) != 1 || got.Live[0] != r.Links[2] || got.Checked != 0 || len(got.Flat)+len(got.Joint) != 0 {
		t.Fatalf("read competing links or ran retrieval: %+v", got)
	}
	r.Links = r.Links[1:]
	got = run(r)
	if len(got.Live) != 2 || got.Live[0] != r.Links[0] || got.Live[1] != r.Links[1] {
		t.Fatalf("disjoint links: %+v", got)
	}
}

func TestActionFanout(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	v := []float32{1, 0}
	a := action{Start: 2, End: 8, Raw: "booked", Predicate: "book", Kind: "verb", Qualified: true}
	r := request{Vector: v, Query: "bike", Inspect: true, Cut: 3, Reports: []report{
		{"a", "bike", 1, v}, {"b", "🚲 booked", 2, v}, {"c", "bike repair", 3, v}},
		Links: [][2]string{{"b", "a"}, {"c", "a"}}, Actions: map[string][]action{"b": {a}}}
	got := run(r)
	if len(got.Live) != 2 || got.Live[0] != r.Links[0] || got.Live[1] != r.Links[1] || got.Checked != 1 || len(got.Joint) != 3 {
		t.Fatalf("%+v", got)
	}
	both := claimProps("🚲 booked €25", []measure{{Start: 9, End: 12, Raw: "€25", Unit: "EUR", Value: "25"}}, []action{a})
	if both["proposedActions"] == nil || both["proposedMeasurements"] == nil {
		t.Fatal("lost field")
	}
	for _, bad := range [][]action{{a, a}, {{Start: 0, End: 1, Raw: "x", Kind: "verb", Predicate: "test"}}, {{Start: 0, End: 1, Raw: "🚲", Kind: "fact", Predicate: "test"}}} {
		func() {
			defer func() {
				if recover() != "invalid graph or result" {
					t.Fatal("accepted invalid action")
				}
			}()
			claimProps("🚲 booked", nil, bad)
		}()
	}
}
