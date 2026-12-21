package main

import (
	"encoding/json"
	"maps"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

type mentions map[string][][]any

// Parent groups provide a route to inspect reports. They do not authorize identity merges.
func readParents(in input, terms mentions, known int) (mentions, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	counts := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(counts["overlap"] == 0)
	positions := map[string]int{}
	texts := map[string][]rune{}
	for i, r := range in.Reports {
		positions[r.ID] = i + 1
		texts[r.ID] = []rune(r.Text)
	}
	result := mentions{}
	for _, key := range slices.Sorted(maps.Keys(terms)) {
		id := g.id()
		n := storage.NodeID(id)
		g.node(n, "Topic", props{"key": key})
		g.add(edge(id, n, n, "PARENT", props{"key": key, "status": "candidate"}))
		last := 0
		for _, r := range terms[key] {
			src := r[0].(string)
			lo, hi := int(r[1].(float64)), int(r[2].(float64))
			pos := positions[src]
			require(pos > last && lo >= 0 && hi > lo && hi <= len(texts[src]))
			last = pos
			g.link(src, id, "IN_PARENT", props{"received": int64(pos), "lo": int64(lo), "hi": int64(hi), "quote": string(texts[src][lo:hi])})
		}
		links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(id), Direction: storage.AdjacentIncoming, Types: []string{"IN_PARENT"}})
		check(err)
		require(len(links) == len(terms[key]))
		slices.SortFunc(links, func(x, y *storage.Edge) int {
			return int(x.Properties["received"].(int64) - y.Properties["received"].(int64))
		})
		for i, l := range links {
			src, ok := storage.ParseEdgeEndpointID(l.StartNode)
			props := l.Properties
			a, b := int(props["lo"].(int64)), int(props["hi"].(int64))
			row := []any{string(src), float64(a), float64(b)}
			require(ok && l.EndNode == endpoint(id) && slices.Equal(row, terms[key][i]))
			require(string(texts[string(src)][a:b]) == props["quote"] && int(props["received"].(int64)) == positions[string(src)])
			if positions[string(src)] <= known {
				result[key] = append(result[key], row)
			}
		}
	}
	return result, counts["cardinality"].(int)
}

func TestRepeatedTerm(t *testing.T) {
	in := input{Reports: []report{{ID: "u1", Text: "Éva owns a bike"}, {ID: "u3", Text: "Jo sold a bike"}}}
	group := mentions{"head/bike": {{"u1", 11., 15.}, {"u3", 10., 14.}}}
	for cut := 0; cut <= 2; cut++ {
		got, held := readParents(in, group, cut)
		if len(got["head/bike"]) != cut || held != 0 {
			t.Fatalf("at %d, got %v", cut, got)
		}
	}
}

func TestParentPaths(t *testing.T) {
	d := folder(t)
	paths, err := filepath.Glob(filepath.Join(d, "members", "*.json"))
	check(err)
	require(len(paths) == 100)
	dest := filepath.Join(d, "projected")
	check(os.Mkdir(dest, 0700))
	total := 0
	for _, path := range paths {
		var in input
		var groups mentions
		file := filepath.Base(path)
		readFixture(d, "input/"+file, &in)
		readFixture(d, "members/"+file, &groups)
		rows, held := readParents(in, groups, len(in.Reports))
		require(len(rows) == len(groups))
		total += held
		b, err := json.Marshal(rows)
		check(err)
		check(os.WriteFile(filepath.Join(dest, file), b, 0600))
		t.Log(in.Scope, len(rows))
	}
	require(total == 57)
}
