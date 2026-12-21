package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

func conflicts(in input) (map[string][]string, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	links := map[string][]string{}
	seen := 0
	for _, r := range in.Reports {
		edges, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(r.ID), Types: []string{"DISPUTES"}, Direction: storage.AdjacentOutgoing})
		check(err)
		for _, e := range edges {
			other, ok := storage.ParseEdgeEndpointID(e.EndNode)
			require(ok && e.StartNode == endpoint(r.ID) && e.Properties["decision"] == "held")
			prior := string(other)
			links[r.ID] = append(links[r.ID], prior)
			links[prior] = append(links[prior], r.ID)
			seen++
		}
	}
	require(seen == c["cardinality"].(int)+c["overlap"].(int))
	for k, x := range links {
		slices.Sort(x)
		links[k] = slices.Compact(x)
	}
	return links, seen
}

func TestDisputedOutsideList(t *testing.T) {
	in := input{Reports: []report{
		{ID: "u1", Fields: []field{{Key: "place", Value: "Cedar"}}},
		{ID: "u3", Fields: []field{{Key: "place", Value: "Elm"}}},
		{ID: "u5"},
	}}
	links, n := conflicts(in)
	require(n == 1 && len(links) == 2 && slices.Equal(links["u1"], []string{"u3"}) && slices.Equal(links["u3"], []string{"u1"}))
}

func TestAllDisputes(t *testing.T) {
	dir := folder(t)
	paths, err := filepath.Glob(filepath.Join(dir, "input", "*.json"))
	check(err)
	output := map[string]map[string][]string{}
	count := 0
	for _, p := range paths {
		var in input
		readFixture(dir, "input/"+filepath.Base(p), &in)
		links, n := conflicts(in)
		output[in.Scope] = links
		count += n
	}
	require(len(output) == 100 && count == 57)
	b, err := json.Marshal(output)
	check(err)
	check(os.WriteFile(filepath.Join(dir, "disputes.json"), b, 0600))
}
