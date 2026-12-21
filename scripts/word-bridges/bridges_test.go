package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type prepared struct {
	Rows    [][]any
	Replies []string
}

func (g *graph) related(id, kind string) []*storage.Edge {
	links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(id), Types: []string{kind}, Direction: storage.AdjacentOutgoing})
	check(err)
	return links
}

func (g *graph) readHints(in input, p prepared) [][]any {
	require(len(in.Reports) == len(p.Replies))
	for i, reply := range p.Replies {
		if reply == "" {
			continue
		}
		src := in.Reports[i].ID
		n := storage.NodeID(src)
		g.add(edge(reply, n, n, "REPLY", props{"pos": int64(i)}))
		g.link(reply, src, "RESPONDS_TO", nil)
	}
	result := make([][]any, 0, len(p.Rows))
	concept := storage.NodeID("lexicon")
	g.node(concept, "Lexicon", nil)
	for _, r := range p.Rows {
		id := g.id()
		g.add(edge(id, concept, concept, "SEARCH_HINT", props{"query": r[0], "candidate": r[1], "weight": r[2], "status": "unverified"}))
		indexes := r[3].([]any)
		require(len(indexes) == 2 || len(indexes) == 3)
		for _, v := range indexes {
			j := int(v.(float64))
			require(p.Replies[j] != "")
			g.link(id, p.Replies[j], "SUGGESTED_BY", nil)
		}
		h, err := g.g.GetEdge(ctx, storage.EdgeID(id))
		check(err)
		require(h.Type == "SEARCH_HINT" && h.Properties["status"] == "unverified")
		positions := []int{}
		for _, link := range g.related(id, "SUGGESTED_BY") {
			aid, ok := storage.ParseEdgeEndpointID(link.EndNode)
			require(ok)
			a, err := g.g.GetEdge(ctx, aid)
			check(err)
			j := int(a.Properties["pos"].(int64))
			require(a.Type == "REPLY" && string(aid) == p.Replies[j])
			parents := g.related(string(aid), "RESPONDS_TO")
			require(len(parents) == 1 && parents[0].EndNode == endpoint(in.Reports[j].ID))
			positions = append(positions, j)
		}
		slices.Sort(positions)
		require(len(positions) == len(indexes))
		for j, k := range positions {
			require(float64(k) == indexes[j] && (j == 0 || positions[j-1] < k))
		}
		result = append(result, []any{h.Properties["query"], h.Properties["candidate"], h.Properties["weight"], positions})
	}
	return result
}

func bridgeGraph(in input, p prepared) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0)
	bridges := g.readHints(in, p)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	answers := []props{}
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	return props{"rows": bridges, "answers": answers}, c["cardinality"].(int)
}

func TestWitness(t *testing.T) {
	in := input{Reports: []report{{ID: "u1", Text: "The bike arrived."}, {ID: "u3", Text: "I sold a bike."}}}
	p := prepared{Replies: []string{"a2", "a4"}, Rows: [][]any{{"bicycle", "bike", 0.7, []any{0., 1.}}}}
	got, n := bridgeGraph(in, p)
	rows := got["rows"].([][]any)
	if n != 0 || len(rows) != 1 || rows[0][2] != 0.7 || !slices.Equal(rows[0][3].([]int), []int{0, 1}) {
		t.Fatal("lost hint support")
	}
}

func TestBridgeCorpus(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "stage", "*.json"))
	check(err)
	require(len(files) == 100)
	dest := filepath.Join(dir, "projected")
	check(os.Mkdir(dest, 0700))
	holds := 0
	for _, path := range files {
		name := filepath.Base(path)
		var in input
		var p prepared
		readFixture(dir, "input/"+name, &in)
		readFixture(dir, "stage/"+name, &p)
		data, n := bridgeGraph(in, p)
		holds += n
		b, err := json.Marshal(data)
		check(err)
		check(os.WriteFile(filepath.Join(dest, name), b, 0600))
		t.Log(name, len(p.Rows), n)
	}
	require(holds == 57)
}
