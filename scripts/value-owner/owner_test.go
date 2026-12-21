package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"testing"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type observation struct {
	Source, Unit, Value string
	Lo, Hi              int
	Spans               [][]any
	Flags               []string
}

// A report and an observation are separately addressable relationships.
// The link carries only provisional argument bindings and source offsets.
func readOwners(in input, groups []group, items []observation) ([]observation, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0)
	paths := g.mentionPaths(in, groups)
	for j, x := range items {
		id := fmt.Sprintf("obs-%d", j)
		n := storage.NodeID(x.Source)
		g.add(edge(id, n, n, "OBSERVATION", props{"unit": x.Unit, "value": x.Value, "lo": x.Lo, "hi": x.Hi}))
		spans, err := json.Marshal(x.Spans)
		check(err)
		flags, err := json.Marshal(x.Flags)
		check(err)
		g.link(x.Source, id, "DESCRIBES", props{"slot": j, "arguments": string(spans), "flags": string(flags), "status": "provisional"})
	}
	out := make([]observation, len(items))
	for _, r := range in.Reports {
		links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(r.ID), Types: []string{"DESCRIBES"}, Direction: storage.AdjacentOutgoing})
		check(err)
		for _, l := range links {
			to, ok := storage.ParseEdgeEndpointID(l.EndNode)
			require(ok && l.StartNode == endpoint(r.ID) && l.Properties["status"] == "provisional")
			j := int(l.Properties["slot"].(int64))
			require(out[j].Source == "" && string(to) == fmt.Sprintf("obs-%d", j))
			v, err := g.g.GetEdge(ctx, to)
			check(err)
			require(v.Type == "OBSERVATION" && v.StartNode == storage.NodeID(r.ID))
			p := v.Properties
			x := observation{Source: r.ID, Unit: p["unit"].(string), Value: p["value"].(string), Lo: int(p["lo"].(int64)), Hi: int(p["hi"].(int64))}
			check(json.Unmarshal([]byte(l.Properties["arguments"].(string)), &x.Spans))
			check(json.Unmarshal([]byte(l.Properties["flags"].(string)), &x.Flags))
			out[j] = x
		}
	}
	same(out, items)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	answers := []props{}
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	if in.Scope != "" {
		var old props
		readFixture(os.Getenv("TRIAL_DIR"), "returned/"+in.Scope+".json", &old)
		same(props{"paths": paths, "answers": answers}, old)
	}
	return out, c["cardinality"].(int)
}
func same(a, b any) {
	x, e := json.Marshal(a)
	check(e)
	y, e := json.Marshal(b)
	check(e)
	require(bytes.Equal(x, y))
}
func TestOwners(t *testing.T) {
	folder(t)
	in := input{Reports: []report{{ID: "u1", Text: "Bike 4"}, {ID: "u3", Text: "Car 4"}}}
	items := []observation{{"u3", "count", "4", 4, 5, [][]any{{0, 3, "car", "nsubj"}}, []string{"modal"}}, {"u1", "count", "4", 5, 6, [][]any{{0, 4, "bike", "nsubj"}}, []string{}}}
	got, held := readOwners(in, nil, items)
	require(held == 0 && got[0].Source == "u3" && got[1].Source == "u1")
}
func TestHistories(t *testing.T) {
	dir := folder(t)
	files, e := filepath.Glob(filepath.Join(dir, "attachments", "*.json"))
	check(e)
	require(len(files) == 100)
	dest := filepath.Join(dir, "bindings")
	check(os.Mkdir(dest, 0700))
	total := 0
	for _, file := range files {
		name := filepath.Base(file)
		var in input
		var groups []group
		var xs []observation
		readFixture(dir, "input/"+name, &in)
		readFixture(dir, "groups/"+name, &groups)
		readFixture(dir, "attachments/"+name, &xs)
		require(in.Scope+".json" == name && len(in.Questions) == 20)
		got, held := readOwners(in, groups, xs)
		total += held
		b, e := json.Marshal(got)
		check(e)
		check(os.WriteFile(filepath.Join(dest, name), b, 0600))
		t.Log(name, len(got), held)
	}
	require(total == 57)
}
