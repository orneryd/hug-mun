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

// Projections in this trial may suggest reads. They cannot satisfy a CURRENT lookup.
type hints struct {
	Scope string
	Rows  []struct {
		ID      string
		Parents []int
	}
}

func history(in input, h hints, expected frozen) ([][]int, int, []props, []props, []props) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0 && len(h.Rows) == len(in.Reports))
	probe(g, in, expected, true, false)
	before := probe(g, in, expected, false, true)
	out := make([][]int, len(h.Rows))
	byID := map[storage.NodeID]int{}
	for i, row := range h.Rows {
		require(row.ID == in.Reports[i].ID)
		for _, j := range row.Parents {
			require(0 <= j && j < i)
			g.link(row.ID, h.Rows[j].ID, "POSSIBLE_PRIOR", props{"status": "unverified"})
		}
		records, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(row.ID), Direction: storage.AdjacentOutgoing, Types: []string{"POSSIBLE_PRIOR"}})
		check(err)
		for _, link := range records {
			j, ok := byID[link.EndNode]
			require(ok && j < i && link.Properties["status"] == "unverified")
			out[i] = append(out[i], j)
		}
		slices.Sort(out[i])
		slices.Reverse(out[i])
		require(slices.Equal(out[i], row.Parents))
		byID[endpoint(row.ID)] = i
	}
	return out, c["cardinality"].(int), probe(g, in, expected, false, false), before, probe(g, in, expected, false, true)
}

func probe(g graph, in input, expected frozen, verify, onlyContent bool) []props {
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	if onlyContent {
		svc.SetRelationshipFulltextProperties([]string{"content"})
	}
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	require(len(expected.Answers) == 20 && len(in.Questions) == 20)
	var observed []props
	for i, q := range in.Questions {
		result := g.answer(svc, q)
		want := expected.Answers[i]
		if verify {
			require(slices.Equal(result["guided"].([]string), want.Guided) && slices.Equal(result["wide"].([]string), want.Wide) && result["before"] == want.Before)
		}
		observed = append(observed, result)
	}
	return observed
}
func TestHistory(t *testing.T) {
	dir := folder(t)
	inFile := readLines[hints](dir, "mentions.jsonl")
	frozenStarts := readLines[frozen](dir, "results.jsonl")
	require(len(inFile) == 100 && len(frozenStarts) == 100)
	f, err := os.OpenFile(filepath.Join(dir, "prior.jsonl"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	check(err)
	defer f.Close()
	cards, edges := 0, 0
	for j, links := range inFile {
		var in input
		readFixture(dir, filepath.Join("input", links.Scope+".json"), &in)
		require(links.Scope == in.Scope && in.Scope == frozenStarts[j].Scope)
		records, count, post, baseline, changed := history(in, links, frozenStarts[j])
		for _, row := range records {
			edges += len(row)
		}
		cards += count
		check(json.NewEncoder(f).Encode(props{"scope": links.Scope, "parents": records, "post": post, "contentStart": baseline, "contentEnd": changed}))
	}
	require(cards == 57)
	t.Logf("cardinality holds=%d prior links=%d", cards, edges)
}

func TestIsolationFixture(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	in := input{Scope: "test", Reports: []report{{ID: "u1", Text: "bike repair"}, {ID: "u2", Text: "shop hours"}, {ID: "u3", Text: "bike returned"}}}
	for range 20 {
		in.Questions = append(in.Questions, question{Text: "bike repair", Base: []string{"u1"}})
	}
	var h hints
	check(json.Unmarshal([]byte(`{"Rows":[{"ID":"u1"},{"ID":"u2"},{"ID":"u3","Parents":[0]}]}`), &h))
	data, err := json.Marshal(run(in, nil))
	check(err)
	var expected frozen
	check(json.Unmarshal(data, &expected))
	parents, cards, _, pre, post := history(in, h, expected)
	if cards != 0 || !slices.Equal(parents[2], []int{0}) || len(pre) != 20 {
		t.Fatal("missing provisional link or probe")
	}
	for i, row := range pre {
		for _, path := range []string{"guided", "wide"} {
			if a := row[path].([]string); len(a) == 0 || !slices.Equal(a, post[i][path].([]string)) {
				t.Fatalf("probe %d changed %s", i, path)
			}
		}
	}
}
