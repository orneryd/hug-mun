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

// The relationship is an observation of text. A shared surface cannot authorize
// a merge or a write to CURRENT or STATE.
type mention struct {
	Source         string
	Lo, Hi         int
	Label, Surface string
}

func (g *graph) names(in input, detected map[string][][]any) []mention {
	require(len(in.Reports) == len(detected))
	index := storage.NodeID("names")
	g.node(index, "Register", nil)
	result := []mention{}
	for _, r := range in.Reports {
		text := []rune(r.Text)
		spans, ok := detected[r.ID]
		require(ok)
		for _, span := range spans {
			a, b := int(span[0].(float64)), int(span[1].(float64))
			require(0 <= a && a < b && b <= len(text))
			key := g.id()
			g.add(edge(key, index, index, "NAME", props{"lo": a, "hi": b, "label": span[2], "status": "unverified"}))
			g.link(key, r.ID, "READ_FROM", nil)
			links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(key), Types: []string{"READ_FROM"}, Direction: storage.AdjacentOutgoing})
			check(err)
			require(len(links) == 1)
			id, ok := storage.ParseEdgeEndpointID(links[0].EndNode)
			require(ok && string(id) == r.ID)
			source, err := g.g.GetEdge(ctx, id)
			check(err)
			m, err := g.g.GetEdge(ctx, storage.EdgeID(key))
			check(err)
			require(m.Type == "NAME" && m.Properties["status"] == "unverified" && source.Type == "REPORT")
			lo := int(m.Properties["lo"].(int64))
			hi := int(m.Properties["hi"].(int64))
			value := string([]rune(source.Properties["content"].(string))[lo:hi])
			require(value == string(text[a:b]))
			result = append(result, mention{string(id), lo, hi, m.Properties["label"].(string), value})
		}
	}
	return result
}

func projectNames(in input, detected map[string][][]any) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0)
	rows := g.names(in, detected)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	answers := []props{}
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	return props{"rows": rows, "answers": answers}, c["cardinality"].(int)
}

func TestNames(t *testing.T) {
	in := input{Reports: []report{{ID: "u1", Text: "🚲 Mára."}, {ID: "u3", Text: "Mára?"}}}
	out, n := projectNames(in, map[string][][]any{"u1": {{2., 6., "PERSON"}}, "u3": {{0., 4., "ORG"}}})
	if n != 0 || !slices.Equal(out["rows"].([]mention), []mention{{"u1", 2, 6, "PERSON", "Mára"}, {"u3", 0, 4, "ORG", "Mára"}}) {
		t.Fatal("mentions changed")
	}
}

func TestRegister(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "recognized", "*.json"))
	check(err)
	require(len(files) == 101)
	dest := filepath.Join(dir, "projected")
	check(os.Mkdir(dest, 0700))
	holds := 0
	for _, path := range files {
		name := filepath.Base(path)
		var in input
		if name == "fiction.json" {
			readFixture(dir, "fiction-input.json", &in)
		} else {
			readFixture(dir, "input/"+name, &in)
		}
		var spans map[string][][]any
		readFixture(dir, "recognized/"+name, &spans)
		result, n := projectNames(in, spans)
		holds += n
		b, err := json.Marshal(result)
		check(err)
		check(os.WriteFile(filepath.Join(dest, name), b, 0600))
		t.Log(name, len(result["rows"].([]mention)), n)
	}
	require(holds == 57)
}
