package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	kp "github.com/orneryd/nornicdb/pkg/knowledgepolicy"
	"github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
)

type observation struct {
	Scope, Source, Metric, Unit, Value string
	Report                             int64
}

type trace struct {
	Scope                                 string
	Before, AfterHistorical, AfterCurrent int64
	Profile                               string
}

func integrated(t *testing.T, pair [2]observation) trace {
	t.Helper()
	ctx := t.Context()
	a, b := pair[0], pair[1]
	require.Equal(t, a.Scope, b.Scope)
	require.Equal(t, a.Unit, b.Unit)
	require.Equal(t, a.Metric, b.Metric)
	require.Less(t, a.Report+1, b.Report)
	db, err := storage.NewBadgerEngineInMemory()
	require.NoError(t, err)
	defer db.Close()
	db.SetDecayEnabled(true)
	acc := kp.NewAccessAccumulator(true, 0)
	db.SetAccessAccumulator(acc)
	flush := kp.NewAccessFlusher(acc, db, time.Hour)
	exec := cypher.NewStorageExecutor(storage.NewNamespacedEngine(db, "probe"))
	run := func(q string, params map[string]any) [][]any {
		t.Helper()
		r, err := exec.Execute(ctx, q, params)
		require.NoError(t, err, q)
		flush.Flush()
		return r.Rows
	}
	for _, q := range policy {
		run(q, nil)
	}
	run("CREATE CONSTRAINT measured_epoch FOR (n:Candidate) REQUIRE temporal.epoch(n.since,n.until) GROUP BY n.scope,n.metric,n.unit", nil)
	run("CREATE INDEX measured_lookup FOR (n:Candidate) ON (n.scope,n.metric,n.unit)", nil)
	// Each slot represents one report turn, never inferred effective validity.
	const write = "CREATE (n:Candidate {scope:$scope,metric:$metric,unit:$unit,since:$start,until:$end,source:$source,value:$value})"
	params := func(o observation) map[string]any {
		return map[string]any{"scope": o.Scope, "metric": o.Metric, "unit": o.Unit, "start": o.Report, "end": o.Report + 1, "source": o.Source, "value": o.Value}
	}
	run(write, params(a))
	run("CREATE (:Unrelated {since:$gap})", map[string]any{"gap": a.Report + 1})
	before := time.Now().UTC()
	run(write, params(b))
	_, err = exec.Execute(ctx, write, params(b))
	require.Error(t, err)
	require.Contains(t, strings.ToLower(err.Error()), "overlap")
	run("MATCH (a:Candidate {source:$a}), (b:Candidate {source:$b}) CREATE (a)-[:NEXT_REPORT]->(b)", map[string]any{"a": a.Source, "b": b.Source})
	after := time.Now().UTC()
	const at = "MATCH (n:Candidate) WHERE n.since <= $tick AND $tick < n.until RETURN n.value AS value"
	const hop = "MATCH (a:Candidate)-[:NEXT_REPORT]->(b:Candidate) WHERE b.since <= $tick AND $tick < b.until RETURN b"
	snapshot := func(mark time.Time, q string, tick int64, col string) [][]any {
		t.Helper()
		stmt := fmt.Sprintf("CALL db.temporal.asOf($recorded,'%s',{tick:$tick}) YIELD row RETURN row.%s AS result", q, col)
		return run(stmt, map[string]any{"recorded": mark, "tick": tick})
	}
	require.Equal(t, [][]any{{a.Value}}, snapshot(before, at, a.Report, "value"))
	require.Empty(t, snapshot(before, at, b.Report, "value"))
	require.Empty(t, snapshot(before, hop, b.Report, "b"))
	require.Empty(t, snapshot(after, at, a.Report+1, "value"))
	require.Equal(t, [][]any{{b.Value}}, snapshot(after, at, b.Report, "value"))
	require.Empty(t, snapshot(after, at, b.Report+1, "value"))
	nodes, err := db.GetNodesByLabel(ctx, "Candidate")
	require.NoError(t, err)
	require.Len(t, nodes, 2)
	var node *storage.Node
	for _, n := range nodes {
		if n.Properties["source"] == b.Source {
			node = n
		}
	}
	require.NotNil(t, node)
	access := func() (int64, string) {
		t.Helper()
		entry, err := db.ReadAccessMeta(kp.AccessMetaReadRequest{Mode: kp.AccessMetaReadPoint, EntityID: string(node.ID)})
		require.NoError(t, err)
		if entry.Entry == nil {
			return 0, ""
		}
		score := db.ScorerForNamespace("probe").ScoreNodeWithProperties(string(node.ID), node.Labels, node.Properties, entry.Entry, node.CreatedAt.UnixNano(), node.UpdatedAt.UnixNano(), node.CreatedAt.Add(24*time.Hour).UnixNano())
		return entry.Entry.Fixed.AccessCount, score.AppliedPromotionProfileName
	}
	var tr trace
	tr.Scope = a.Scope
	tr.Before, _ = access()
	require.Zero(t, tr.Before)
	require.Empty(t, snapshot(after, hop, a.Report+1, "b"))
	require.Equal(t, [][]any{{b.Value}}, snapshot(after, hop+".value AS value", b.Report, "value"))
	metadata, _ := access()
	require.Equal(t, tr.Before, metadata)
	for range 3 {
		require.Len(t, snapshot(after, hop, b.Report, "b"), 1)
	}
	tr.AfterHistorical, tr.Profile = access()
	require.Equal(t, int64(3), tr.AfterHistorical)
	require.Equal(t, "review_tier", tr.Profile)
	for range 3 {
		require.Len(t, run(hop, map[string]any{"tick": b.Report}), 1)
	}
	tr.AfterCurrent, tr.Profile = access()
	require.Equal(t, tr.AfterHistorical+3, tr.AfterCurrent)
	require.Equal(t, "review_tier", tr.Profile)
	again, err := db.GetNode(ctx, node.ID)
	require.NoError(t, err)
	require.Equal(t, node.Properties, again.Properties)
	require.Equal(t, [][]any{{a.Value}}, snapshot(before, at, a.Report, "value"))
	return tr
}

func TestBindingTimeline(t *testing.T) {
	pair := [2]observation{{"control", "earlier", "latency", "s", "0.1", 1}, {"control", "later", "latency", "s", "0.2", 5}}
	t.Logf("control %+v", integrated(t, pair))
	if path := os.Getenv("HUG_MUN_MEASURES"); path != "" {
		data, err := os.ReadFile(path)
		require.NoError(t, err)
		var pairs [][2]observation
		require.NoError(t, json.Unmarshal(data, &pairs))
		require.NotEmpty(t, pairs)
		for _, p := range pairs {
			result := integrated(t, p)
			t.Logf("binding %s %d %d %d %s", result.Scope, result.Before, result.AfterHistorical, result.AfterCurrent, result.Profile)
		}
	}
}
