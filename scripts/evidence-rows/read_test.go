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

// A field lead is an addressable observation, never a CURRENT or STATE edge.
func fields(in input, raw [][]any, numPlans int, query string) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	counters := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(counters["overlap"] == 0)
	byKind := map[string]int{}
	known := 0
	for j, row := range raw {
		require(len(row) == 9)
		source := row[0].(string)
		record, err := strconv.Atoi(source[1:])
		check(err)
		known = max(known, record)
		byKind[row[1].(string)]++
		id := g.id()
		n := storage.NodeID(id)
		g.node(n, "Evidence", props{"seq": int64(j), "source": source, "kind": row[1], "val": row[2], "role": row[3], "issue": row[4], "precision": row[5], "quote": row[6], "start": int64(row[7].(float64)), "stop": int64(row[8].(float64)), "recorded": int64(record)})
		g.add(edge(id, n, n, "OBSERVATION", nil))
		g.link(source, id, "REPORTS", nil)
		edges, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(id), Types: []string{"REPORTS"}, Direction: storage.AdjacentIncoming})
		check(err)
		require(len(edges) == 1 && edges[0].StartNode == endpoint(source))
	}
	// Materialize the two field inventories once per conversation.
	exec := cypher.NewStorageExecutor(g.g)
	recovered := make([][]any, len(raw))
	for _, kind := range []string{"date", "quantity"} {

		res, err := exec.Execute(ctx, query, props{"kind": kind, "known": int64(known)})
		check(err)
		require(len(res.Rows) == byKind[kind])
		for _, r := range res.Rows {
			j := int(r[0].(int64))
			require(recovered[j] == nil)
			want, _ := json.Marshal(raw[j])
			got, _ := json.Marshal(r[1:10])
			require(string(want) == string(got))
			require(r[10] == int64(mustInt(raw[j][0].(string)[1:])))
			recovered[j] = r[1:10]
		}
	}
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	var answers []props
	require(numPlans == len(in.Questions))
	for _, q := range in.Questions {
		require(len(q.Base) >= 4)
		ans := g.answer(svc, q)
		require(slices.Equal(q.Base, ans["guided"].([]string)[:len(q.Base)]))
		answers = append(answers, ans)
	}
	return props{"scope": in.Scope, "answers": answers, "fields": recovered}, counters["cardinality"].(int)
}
func mustInt(s string) int { v, e := strconv.Atoi(s); check(e); return v }
func TestFields(t *testing.T) {
	dir := folder(t)
	var plans map[string][]json.RawMessage
	readFixture(dir, "plans.json", &plans)
	query, err := os.ReadFile(filepath.Join(dir, "field.cypher"))
	check(err)
	file, err := os.OpenFile(filepath.Join(dir, "native.jsonl"), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	check(err)
	defer file.Close()
	keys := []string{}
	for scope := range plans {
		keys = append(keys, scope)
	}
	slices.Sort(keys)
	total, cards := 0, 0
	for _, scope := range keys {
		var in input
		var obs [][]any
		readFixture(dir, "input/"+scope+".json", &in)
		readFixture(dir, "typed/"+scope+".json", &obs)
		out, n := fields(in, obs, len(plans[scope]), string(query))
		check(json.NewEncoder(file).Encode(out))
		total += len(obs)
		cards += n
	}
	require(len(keys) == 100 && cards == 57)
	t.Logf("fields=%d holds=%d", total, cards)
}
