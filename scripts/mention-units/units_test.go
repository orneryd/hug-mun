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

type unitRecord struct {
	Parts [][]any `json:"parts"`
	Edges [][]any `json:"edges"`
	Dates [][]any `json:"dates"`
}

func asJSON(v any) string {
	b, err := json.Marshal(v)
	check(err)
	return string(b)
}
func ordinal(v any) int { return int(v.(float64)) }
func links(g *graph, id, kind string) []*storage.Edge {
	es, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(id), Types: []string{kind}, Direction: storage.AdjacentOutgoing})
	check(err)
	return es
}
func object(e *storage.Edge) string {
	id, ok := storage.ParseEdgeEndpointID(e.EndNode)
	require(ok)
	return string(id)
}

// Each report owns one written chain. A stated relationship between predicates
// is an independent, provisional pointer, including when both are in one unit.
func project(g *graph, r report, input unitRecord) unitRecord {
	text := []rune(r.Text)
	heads := map[int]string{}
	last := ""
	end := 0
	n := storage.NodeID(r.ID)
	for _, part := range input.Parts {
		lo, hi := ordinal(part[0]), ordinal(part[1])
		require(end == lo && lo < hi && hi <= len(text))
		end = hi
		id := g.id()
		for _, h := range part[2].([]any) {
			j := ordinal(h)
			require(j >= lo && j < hi && heads[j] == "")
			heads[j] = id
		}
		g.add(edge(id, n, n, "MENTION", props{"offsets": asJSON(part), "status": "provisional", "source": r.ID}))
		if last == "" {
			g.link(r.ID, id, "FIRST_MENTION", nil)
		} else {
			g.link(last, id, "NEXT_MENTION", nil)
		}
		last = id
	}
	require(end == len(text))
	for j, rel := range input.Edges {
		a, b := heads[ordinal(rel[0])], heads[ordinal(rel[1])]
		lo, hi := ordinal(rel[2]), ordinal(rel[3])
		require(a != "" && b != "" && lo >= 0 && hi <= len(text) && hi > lo)
		kind := "REVIEW_ORDER"
		if len(rel[5].([]any)) == 0 {
			kind = "STATED_BEFORE"
		}
		g.link(a, b, kind, props{"entry": asJSON(rel), "seq": int64(j), "cue": string(text[lo:hi])})
	}
	for j, d := range input.Dates {
		a := heads[ordinal(d[0])]
		require(a != "")
		g.link(a, r.ID, "DATED_BY", props{"entry": asJSON(d), "seq": int64(j)})
	}
	result := unitRecord{[][]any{}, make([][]any, len(input.Edges)), make([][]any, len(input.Dates))}
	next := links(g, r.ID, "FIRST_MENTION")
	for len(next) > 0 {
		require(len(next) == 1 && len(result.Parts) < len(input.Parts))
		id := object(next[0])
		e, err := g.g.GetEdge(ctx, storage.EdgeID(id))
		check(err)
		require(e.Type == "MENTION" && e.Properties["source"] == r.ID && e.Properties["status"] == "provisional")
		var part []any
		check(json.Unmarshal([]byte(e.Properties["offsets"].(string)), &part))
		result.Parts = append(result.Parts, part)
		for _, kind := range []string{"DATED_BY", "STATED_BEFORE", "REVIEW_ORDER"} {
			for _, l := range links(g, id, kind) {
				p := l.Properties
				j := p["seq"].(int64)
				var v []any
				check(json.Unmarshal([]byte(p["entry"].(string)), &v))
				require(heads[ordinal(v[0])] == id)
				if kind == "DATED_BY" {
					require(object(l) == r.ID && result.Dates[j] == nil)
					result.Dates[j] = v
				} else {
					require(object(l) == heads[ordinal(v[1])] && result.Edges[j] == nil)
					require((kind == "REVIEW_ORDER") == (len(v[5].([]any)) != 0))
					require(p["cue"] == string(text[ordinal(v[2]):ordinal(v[3])]))
					result.Edges[j] = v
				}
			}
		}
		next = links(g, id, "NEXT_MENTION")
	}
	require(asJSON(input) == asJSON(result))
	return result
}

func materialize(in input, rows map[string]unitRecord) (map[string]unitRecord, []props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0 && len(rows) == len(in.Reports))
	out := map[string]unitRecord{}
	for _, r := range in.Reports {
		out[r.ID] = project(&g, r, rows[r.ID])
	}
	answers := []props{}
	if len(in.Questions) > 0 {
		svc := search.NewService(g.g, 2, nil)
		defer svc.Close()
		svc.SetRelationshipFulltextProperties([]string{"content"})
		svc.EnableRelationshipSearch(nil)
		svc.StartRelationshipIndex()
		for _, q := range in.Questions {
			answers = append(answers, g.answer(svc, q))
		}
	}
	return out, answers, c["cardinality"].(int)
}

func TestReversed(t *testing.T) {
	in := input{Reports: []report{{ID: "u1", Text: "Éva left after Jo paid."}}}
	var row unitRecord
	check(json.Unmarshal([]byte(`{"parts":[[0,9,[4]],[9,23,[18]]],"edges":[[18,4,9,14,"after",[]],[4,18,9,14,"after",["tense"]]],"dates":[]}`), &row))
	got, _, holds := materialize(in, map[string]unitRecord{"u1": row})
	if holds != 0 || asJSON(got["u1"]) != asJSON(row) {
		t.Fatal("lost competing orders")
	}
}

func TestUnits(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "units", "*.json"))
	check(err)
	require(len(files) == 101)
	slices.Sort(files)
	dest := filepath.Join(dir, "projected")
	check(os.Mkdir(dest, 0700))
	holds := 0
	for _, file := range files {
		name := filepath.Base(file)
		var in input
		var rows map[string]unitRecord
		inputFile := "input/" + name
		if name == "fiction.json" {
			inputFile = "fiction-input.json"
		}
		readFixture(dir, inputFile, &in)
		readFixture(dir, "units/"+name, &rows)
		got, answers, h := materialize(in, rows)
		holds += h
		check(os.WriteFile(filepath.Join(dest, name), []byte(asJSON(props{"rows": got, "answers": answers})), 0600))
		t.Log(name, len(got), h)
	}
	require(holds == 57)
}
