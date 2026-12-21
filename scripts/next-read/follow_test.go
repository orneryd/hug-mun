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

type followStep struct {
	Index, Cut int
	Query      string
	Base       []string
}

// The original text and the request fragment use identical graph starts.
// The shared answer routine expands both NEXT and dispute relationships.
func additional(in input, steps []followStep, restart bool) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	counts := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(counts["overlap"] == 0)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	answers := []props{}
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	more := []props{}
	for _, step := range steps {
		result := props{"cut": step.Cut, "index": step.Index}
		if step.Query != "" {
			if restart {
				require(len(step.Base) >= 1 && len(step.Base) <= 4)
				result["new"] = g.answer(svc, question{Text: step.Query, Base: step.Base})
				more = append(more, result)
				continue
			}
			require(len(step.Base) == 4)
			result["whole"] = g.answer(svc, question{Text: in.Questions[step.Index].Text, Base: step.Base})
			result["part"] = g.answer(svc, question{Text: step.Query, Base: step.Base})
		} else {
			require(len(step.Base) == 0)
		}
		more = append(more, result)
	}
	return props{"answers": answers, "more": more}, counts["cardinality"].(int)
}

func TestSecond(t *testing.T) {
	folder(t)
	base := []string{"u1", "u2", "u3", "u4"}
	in := input{Reports: []report{{ID: "u1", Text: "door"}, {ID: "u2", Text: "door"}, {ID: "u3", Text: "door"}, {ID: "u4", Text: "door"}, {ID: "u5", Text: "parcel"}}, Questions: []question{{Text: "door", Base: base}}}
	got, n := additional(in, []followStep{{Index: 0, Cut: 4, Base: base, Query: "parcel"}, {Index: 0, Cut: 4}}, false)
	next := got["more"].([]props)
	if n != 0 || len(next) != 2 || len(next[1]) != 2 {
		t.Fatal("unexpected expansion")
	}
	for _, kind := range []string{"whole", "part"} {
		rows := next[0][kind].(props)
		if !slices.Equal(rows["base"].([]string), base) {
			t.Fatal("starts changed")
		}
		for _, channel := range []string{"guided", "wide"} {
			if slices.Contains(rows[channel].([]string), "u5") != (kind == "part") {
				t.Fatal("bad hit for", kind, channel, rows)
			}
		}
	}
}

func TestRepeatCorpus(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "queries", "*.json"))
	check(err)
	require(len(files) == 100)
	dest := filepath.Join(dir, "projected")
	check(os.Mkdir(dest, 0700))
	holds := 0
	for _, path := range files {
		name := filepath.Base(path)
		var in input
		var steps []followStep
		readFixture(dir, "input/"+name, &in)
		readFixture(dir, "queries/"+name, &steps)
		require(len(in.Questions) == 20 && len(steps) == 40)
		result, n := additional(in, steps, false)
		holds += n
		b, err := json.Marshal(result)
		check(err)
		check(os.WriteFile(filepath.Join(dest, name), b, 0600))
		t.Log(name, n)
	}
	require(holds == 57)
}
