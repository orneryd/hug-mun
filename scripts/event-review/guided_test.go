package main

import (
	"encoding/json"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
	"os"
	"path/filepath"
	"slices"
	"testing"
)

// Reuse the existing relationship index and guided query. Only pre-closure
// destinations can change rank. The complete dispute set is checked separately.
func walk(in input, reads map[string]question) props {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	g.ingest(in, func(_, _, _, _ string) string { return "insufficient" })
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	result := props{}
	for key, q := range reads {
		require(len(q.Base) > 0 && len(q.Base) <= 4)
		row := g.answer(svc, q)
		before := row["before"].(int)
		ids := row["guided"].([]string)
		require(slices.Equal(ids[:len(q.Base)], q.Base))
		result[key] = props{"starts": q.Base, "neighbors": ids[len(q.Base):before], "held": row["held"]}
	}
	return result
}

func TestWalk(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	in := input{Reports: []report{{ID: "a", Text: "circle"}, {ID: "b", Text: "square"}, {ID: "c", Text: "triangle"}}}
	got := walk(in, map[string]question{"q": {Text: "triangle", Base: []string{"a"}}})
	if !slices.Equal(got["q"].(props)["neighbors"].([]string), []string{"c"}) {
		t.Fatalf("unexpected neighbors %v", got)
	}
}

func TestHistories(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	d := os.Getenv("TRIAL_DIR")
	paths, err := filepath.Glob(filepath.Join(d, "queries", "*.json"))
	check(err)
	require(len(paths) > 54)
	for _, path := range paths {
		buf, err := os.ReadFile(path)
		check(err)
		var x struct {
			Reports []report
			Reads   map[string]question
		}
		check(json.Unmarshal(buf, &x))
		out, err := json.Marshal(walk(input{Reports: x.Reports}, x.Reads))
		check(err)
		check(os.WriteFile(filepath.Join(d, "walks", filepath.Base(path)), out, 0600))
	}
}
