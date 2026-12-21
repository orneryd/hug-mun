// Compiled by native.sh alongside the frozen evidence graph harness.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type proposal struct {
	Requests map[string][][]any
	Links    map[string][][]any
}

// Identical source and offsets denote the same mention, even when it is
// tentatively linked to several requests.
func readLinks(g *graph, data proposal) map[string][][]any {
	spans := map[string]bool{}
	add := func(source, kind string, lo, hi any) string {
		a, b := int(lo.(float64)), int(hi.(float64))
		require(a >= 0 && b > a)
		id := fmt.Sprintf("%s-%s-%d-%d", kind, source, a, b)
		if !spans[id] {
			n := storage.NodeID(source)
			g.add(edge(id, n, n, kind, props{"lo": a, "hi": b, "source": source}))
			spans[id] = true
		}
		return id
	}
	for k, rows := range data.Requests {
		for _, r := range rows {
			add(k, "REQUEST", r[0], r[1])
		}
	}
	from := map[string]bool{}
	got := map[string][][]any{}
	for k, rows := range data.Links {
		if len(rows) == 0 {
			continue
		}
		g.node(storage.NodeID(k), "Reply", nil)
		got[k] = make([][]any, len(rows))
		for i, row := range rows {
			before := len(spans)
			a := add(row[0].(string), "REQUEST", row[1], row[2])
			require(len(spans) == before)
			b := add(k, "RESPONSE_PART", row[3], row[4])
			common, err := json.Marshal(row[5])
			check(err)
			g.link(a, b, "POSSIBLE_RESPONSE", props{"status": "provisional", "slot": i, "common": string(common), "earlier": row[6]})
			from[a] = true
		}
	}
	for a := range from {
		request, err := g.g.GetEdge(ctx, storage.EdgeID(a))
		check(err)
		require(request.Type == "REQUEST")
		edges, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(a), Types: []string{"POSSIBLE_RESPONSE"}, Direction: storage.AdjacentOutgoing})
		check(err)
		for _, e := range edges {
			id, ok := storage.ParseEdgeEndpointID(e.EndNode)
			require(ok && e.StartNode == endpoint(a) && e.Properties["status"] == "provisional")
			part, err := g.g.GetEdge(ctx, id)
			check(err)
			require(part.Type == "RESPONSE_PART")
			p, q := request.Properties, part.Properties
			k := q["source"].(string)
			i := int(e.Properties["slot"].(int64))
			require(got[k][i] == nil)
			var terms []string
			check(json.Unmarshal([]byte(e.Properties["common"].(string)), &terms))
			require(len(terms) > 0 && slices.IsSorted(terms))
			got[k][i] = []any{p["source"], p["lo"], p["hi"], q["lo"], q["hi"], terms, e.Properties["earlier"]}
		}
	}
	for k, rows := range data.Links {
		if len(rows) == 0 {
			got[k] = [][]any{}
		}
	}
	same(got, data.Links)
	return got
}

func TestSplitResponse(t *testing.T) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	g.node("u1", "Source", nil)
	g.node("u3", "Source", nil)
	var p proposal
	check(json.Unmarshal([]byte(`{"requests":{"u1":[[0,3,["abc"]]],"u3":[[0,5,["abc"]]]},"links":{"a2":[],"a4":[["u1",0,3,1,4,["abc"],true],["u3",0,5,1,4,["abc"],false],["u3",0,5,6,8,["abc"],false]]}}`), &p))
	r := readLinks(&g, p)
	require(len(r["a2"]) == 0 && len(r["a4"]) == 3)
}

func nativeHistory(dir, name string) int {
	var in input
	var groups []group
	var p proposal
	var control props
	readFixture(dir, "input/"+name, &in)
	readFixture(dir, "groups/"+name, &groups)
	readFixture(dir, "returned/"+name, &control)
	readFixture(dir, "proposals/"+name, &p)
	require(in.Scope+".json" == name && len(in.Questions) == 20)
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0)
	paths := g.mentionPaths(in, groups)
	links := readLinks(&g, p)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	answers := []props{}
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	same(props{"paths": paths, "answers": answers}, control)
	b, e := json.Marshal(links)
	check(e)
	check(os.WriteFile(filepath.Join(dir, "links", name), b, 0600))
	return c["cardinality"].(int)
}

func TestResponseHistories(t *testing.T) {
	dir := folder(t)
	files, e := filepath.Glob(filepath.Join(dir, "proposals", "*.json"))
	check(e)
	require(len(files) == 100)
	check(os.Mkdir(filepath.Join(dir, "links"), 0700))
	total := 0
	for _, f := range files {
		n := filepath.Base(f)
		total += nativeHistory(dir, n)
		t.Log(n, total)
	}
	require(total == 57)
}
