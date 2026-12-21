package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

func seq(id string) int64 { n, err := strconv.Atoi(id[1:]); check(err); return int64(n) }

func freeze(in input, observations [][]any, query string, cutoff int64) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	counts := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(counts["overlap"] == 0)
	raw := map[string][]rune{}
	for _, r := range in.Reports {
		raw[r.ID] = []rune(r.Text)
	}
	visible := 0
	for i, x := range observations {
		require(len(x) == 11)
		src := x[0].(string)
		a, b := int(x[1].(float64)), int(x[2].(float64))
		require(string(raw[src][a:b]) == x[10].(string) && a < b)
		if seq(src) <= cutoff {
			visible++
		}
		id := g.id()
		n := storage.NodeID(id)
		g.node(n, "Observation", props{"seq": int64(i), "source": src, "lo": a, "hi": b, "unit": x[3], "literal": x[4], "localTerms": x[5], "qualified": x[6], "headSpans": x[7], "boundaryLo": x[8], "boundaryHi": x[9], "quote": x[10], "recorded": seq(src)})
		g.add(edge(id, n, n, "MENTION", props{"status": "unverified"}))
		g.link(src, id, "SUPPLIES", nil)
		links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(id), Direction: storage.AdjacentIncoming, Types: []string{"SUPPLIES"}})
		check(err)
		require(len(links) == 1 && links[0].StartNode == endpoint(src))
	}
	ex := cypher.NewStorageExecutor(g.g)
	selectedRows(ex, in.Scope, cutoff, observations)
	result, err := ex.Execute(ctx, query, props{"known": cutoff})
	check(err)
	require(len(result.Rows) == visible)
	values := make([][]any, 0, visible)
	for _, r := range result.Rows {
		i := r[0].(int64)
		require(seq(r[1].(string)) == r[12].(int64) && seq(r[1].(string)) <= cutoff)
		got, err := json.Marshal(r[1:12])
		check(err)
		want, err := json.Marshal(observations[i])
		check(err)
		if !slices.Equal(want, got) {
			panic("observation mismatch")
		}
		values = append(values, r[1:12])
	}
	disputes := make([][]string, 0)
	for _, r := range in.Reports {
		if len(r.Fields) == 0 || seq(r.ID) > cutoff {
			continue
		}
		links, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(r.ID), Direction: storage.AdjacentOutgoing, Types: []string{"DISPUTES"}})
		check(err)
		for _, l := range links {
			prior, ok := storage.ParseEdgeEndpointID(l.EndNode)
			require(ok && l.Properties["decision"] == "held" && seq(string(prior)) <= seq(r.ID))
			disputes = append(disputes, []string{r.ID, string(prior), l.Properties["slot"].(string)})
		}
	}
	// Guided lists apply only at the full conversation snapshot.
	answers := make([]props, 0)
	if len(in.Questions) > 0 {
		require(cutoff >= seq(in.Reports[len(in.Reports)-1].ID))
		svc := search.NewService(g.g, 2, nil)
		defer svc.Close()
		svc.SetRelationshipFulltextProperties([]string{"content"})
		svc.EnableRelationshipSearch(nil)
		svc.StartRelationshipIndex()
		for _, q := range in.Questions {
			answers = append(answers, g.answer(svc, q))
		}
	}
	return props{"scope": in.Scope, "answers": answers, "values": values, "disputes": disputes}, counts["cardinality"].(int)
}

func TestVisibleObservation(t *testing.T) {
	d := folder(t)
	q, err := os.ReadFile(filepath.Join(d, "fields.cypher"))
	check(err)
	in := input{Reports: []report{
		{ID: "u1", Text: "Éva: $5", Fields: []field{{Key: "price", Value: "$5"}, {Key: "weight", Value: "3 kg"}}},
		{ID: "u3", Text: "Fee: $6", Fields: []field{{Key: "price", Value: "$6"}}},
	}}
	var fields [][]any
	for _, r := range in.Reports {
		fields = append(fields, []any{r.ID, 5., 7., "currency", r.Fields[0].Value, []any{"fee"}, false, []any{[]any{0., 3.}}, 0., 7., r.Fields[0].Value})
	}
	for _, k := range []int64{0, 1, 3} {
		out, holds := freeze(in, fields, string(q), k)
		require(holds == 1 && len(out["values"].([][]any)) == int((k+1)/2))
		links := out["disputes"].([][]string)
		if k < 3 {
			require(len(links) == 0)
		} else {
			require(len(links) == 1 && slices.Equal(links[0], []string{"u3", "u1", "price"}))
		}
	}
}

func TestAllObservations(t *testing.T) {
	d := folder(t)
	q, err := os.ReadFile(filepath.Join(d, "fields.cypher"))
	check(err)
	paths, err := filepath.Glob(filepath.Join(d, "input", "*.json"))
	check(err)
	require(len(paths) == 100)
	f, err := os.OpenFile(filepath.Join(d, "fields.jsonl"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	check(err)
	defer f.Close()
	holds, n := 0, 0
	for _, path := range paths {
		var in input
		var obs [][]any
		name := filepath.Base(path)
		readFixture(d, "input/"+name, &in)
		readFixture(d, "parsed/"+name, &obs)
		out, c := freeze(in, obs, string(q), seq(in.Reports[len(in.Reports)-1].ID))
		require(len(out["disputes"].([][]string)) == c)
		holds += c
		n += len(obs)
		check(json.NewEncoder(f).Encode(out))
		t.Log(in.Scope, len(obs))
	}
	require(holds == 57)
	t.Log("observations", n, "held", holds)
}
