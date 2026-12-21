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

type group struct {
	Role, Form string
	Items      []struct {
		ID   string
		Refs [][]any
	}
}

// Chain report relationships along each provisional spelling in reporting order.
// The ordinal addresses the role, surface and offset list in this snapshot.
func (g *graph) mentionPaths(in input, groups []group) [][]string {
	pos := map[string]int{}
	for i, r := range in.Reports {
		pos[r.ID] = i + 1
	}
	for i, x := range groups {
		require(x.Form != "" && x.Role != "" && len(x.Items) >= 2 && len(x.Items) <= 64)
		last := ""
		for _, item := range x.Items {
			require(pos[item.ID] > pos[last] && len(item.Refs) > 0)
			if last != "" {
				g.link(last, item.ID, "NEXT_MENTION", props{"slot": i, "status": "provisional"})
			}
			last = item.ID
		}
	}
	paths := make([][]string, len(groups))
	for _, r := range in.Reports {
		links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(r.ID), Types: []string{"NEXT_MENTION"}, Direction: storage.AdjacentOutgoing})
		check(err)
		for _, link := range links {
			to, ok := storage.ParseEdgeEndpointID(link.EndNode)
			require(ok && link.StartNode == endpoint(r.ID) && link.Properties["status"] == "provisional")
			target, err := g.g.GetEdge(ctx, to)
			check(err)
			require(target.Type == "REPORT" && pos[r.ID] < pos[string(to)])
			i := int(link.Properties["slot"].(int64))
			if len(paths[i]) == 0 {
				paths[i] = append(paths[i], r.ID)
			}
			require(paths[i][len(paths[i])-1] == r.ID)
			paths[i] = append(paths[i], string(to))
		}
	}
	for i, x := range groups {
		require(len(paths[i]) == len(x.Items))
		for j, m := range x.Items {
			require(m.ID == paths[i][j])
		}
	}
	return paths
}

func projectMentions(in input, groups []group) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0)
	paths := g.mentionPaths(in, groups)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	answers := []props{}
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	return props{"paths": paths, "answers": answers}, c["cardinality"].(int)
}

func TestDistinct(t *testing.T) {
	folder(t)
	var entries []group
	check(json.Unmarshal([]byte(`[{"role":"actor","form":"alex","items":[{"id":"u1","refs":[[0,4]]},{"id":"u3","refs":[[0,4]]}]},{"role":"object","form":"bike","items":[{"id":"u1","refs":[[11,15]]},{"id":"u2","refs":[[10,14]]}]}]`), &entries))
	got, held := projectMentions(input{Reports: []report{{ID: "u1", Text: "Alex fixed bike"}, {ID: "u2", Text: "Sam found bike"}, {ID: "u3", Text: "Alex called"}}}, entries)
	paths := got["paths"].([][]string)
	if held != 0 || !slices.Equal(paths[0], []string{"u1", "u3"}) || !slices.Equal(paths[1], []string{"u1", "u2"}) {
		t.Fatal(paths)
	}
}

func TestPaths(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "groups", "*.json"))
	check(err)
	require(len(files) == 100)
	dest := filepath.Join(dir, "returned")
	check(os.Mkdir(dest, 0700))
	total := 0
	for _, file := range files {
		var in input
		var entries []group
		name := filepath.Base(file)
		readFixture(dir, "input/"+name, &in)
		readFixture(dir, "groups/"+name, &entries)
		require(len(in.Questions) == 20)
		got, held := projectMentions(in, entries)
		total += held
		b, err := json.Marshal(got)
		check(err)
		check(os.WriteFile(filepath.Join(dest, name), b, 0600))
		t.Log(name, len(entries), held)
	}
	require(total == 57)
}
