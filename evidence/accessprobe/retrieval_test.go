package main

import (
	"encoding/json"
	"fmt"
	"github.com/orneryd/nornicdb/pkg/cypher"
	kp "github.com/orneryd/nornicdb/pkg/knowledgepolicy"
	"github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
	"os"
	"testing"
	"time"
)

type panel struct {
	Scope     string
	Nodes     []observation
	Questions [][]string
}

type linkHit struct {
	Source   string
	Reads    int64
	Promoted bool
}

func replayPanel(t *testing.T, p panel) [][]linkHit {
	t.Helper()
	ctx := t.Context()
	db, err := storage.NewBadgerEngineInMemory()
	require.NoError(t, err)
	defer db.Close()
	db.SetDecayEnabled(true)
	acc := kp.NewAccessAccumulator(true, 0)
	db.SetAccessAccumulator(acc)
	flusher := kp.NewAccessFlusher(acc, db, time.Hour)
	exec := cypher.NewStorageExecutor(storage.NewNamespacedEngine(db, "probe"))
	run := func(stmt string, params map[string]any) [][]any {
		t.Helper()
		r, err := exec.Execute(ctx, stmt, params)
		require.NoError(t, err, stmt)
		flusher.Flush()
		return r.Rows
	}
	for _, stmt := range policy {
		run(stmt, nil)
	}
	run("CREATE CONSTRAINT measured_epoch FOR (n:Candidate) REQUIRE temporal.epoch(n.since,n.until) GROUP BY n.scope,n.metric,n.unit", nil)
	run("CREATE INDEX measured_source FOR (n:Candidate) ON (n.source)", nil)
	last := map[[2]string]observation{}
	for i, n := range p.Nodes {
		require.Equal(t, p.Scope, n.Scope)
		run("CREATE (:Candidate {source:$src,key:$id,metric:$metric,unit:$unit,scope:$scope,since:$start,until:$end,value:$value})", map[string]any{"src": n.Source, "id": int64(i), "metric": n.Metric, "unit": n.Unit, "scope": n.Scope, "start": n.Report, "end": n.Report + 1, "value": n.Value})
		slot := [2]string{n.Metric, n.Unit}
		if prev, ok := last[slot]; ok {
			require.Less(t, prev.Report, n.Report)
			run("MATCH (a:Candidate {source:$a,metric:$metric,unit:$unit}), (b:Candidate {key:$id}) CREATE (a)-[:NEXT_REPORT]->(b)", map[string]any{"a": prev.Source, "metric": n.Metric, "unit": n.Unit, "id": int64(i)})
		}
		last[slot] = n
	}
	at := time.Now().UTC()
	nodes, err := db.GetNodesByLabel(ctx, "Candidate")
	require.NoError(t, err)
	require.Len(t, nodes, len(p.Nodes))
	counts := map[storage.NodeID]int64{}
	read := func(n *storage.Node) (int64, bool) {
		entry, err := db.ReadAccessMeta(kp.AccessMetaReadRequest{Mode: kp.AccessMetaReadPoint, EntityID: string(n.ID)})
		require.NoError(t, err)
		if entry.Entry == nil {
			return 0, false
		}
		s := db.ScorerForNamespace("probe").ScoreNodeWithProperties(string(n.ID), n.Labels, n.Properties, entry.Entry, n.CreatedAt.UnixNano(), n.UpdatedAt.UnixNano(), n.CreatedAt.Add(24*time.Hour).UnixNano())
		return entry.Entry.Fixed.AccessCount, s.AppliedPromotionProfileName == "review_tier"
	}
	for _, n := range nodes {
		c, _ := read(n)
		require.Zero(t, c)
	}
	hits := make([][]linkHit, len(p.Questions))
	for i, seeds := range p.Questions {
		ids := make([]any, len(seeds))
		for j, k := range seeds {
			ids[j] = k
		}
		rows := run("CALL db.temporal.asOf($at,'MATCH (a:Candidate)-[:NEXT_REPORT]->(b:Candidate) WHERE a.source IN $ids RETURN b',{ids:$ids}) YIELD row RETURN row.b AS target", map[string]any{"at": at, "ids": ids})
		hits[i] = []linkHit{}
		for _, n := range nodes {
			c, promoted := read(n)
			if c == counts[n.ID] {
				continue
			}
			require.Equal(t, counts[n.ID]+1, c)
			require.Equal(t, c >= 3, promoted)
			counts[n.ID] = c
			hits[i] = append(hits[i], linkHit{n.Properties["source"].(string), c, promoted})
		}
		require.Len(t, hits[i], len(rows), p.Scope)
	}
	return hits
}

func TestMeasuredRecall(t *testing.T) {
	a := observation{"control", "a", "latency", "s", "0.1", 1}
	b := observation{"control", "b", "latency", "s", "0.2", 7}
	c := observation{"control", "c", "budget", "EUR", "8", 2}
	got := replayPanel(t, panel{"control", []observation{a, c, b}, [][]string{{"a"}, {"a"}, {"c"}, {"a"}}})
	require.Equal(t, [][]linkHit{{{"b", 1, false}}, {{"b", 2, false}}, {}, {{"b", 3, true}}}, got)
	if dir := os.Getenv("HUG_MUN_PANEL"); dir != "" {
		data, err := os.ReadFile(dir + "/panel.json")
		require.NoError(t, err)
		var panels []panel
		require.NoError(t, json.Unmarshal(data, &panels))
		require.Len(t, panels, 100)
		results := map[string][][]linkHit{}
		for _, p := range panels {
			t.Log(fmt.Sprintf("replay %s", p.Scope))
			results[p.Scope] = replayPanel(t, p)
		}
		data, err = json.Marshal(results)
		require.NoError(t, err)
		require.NoError(t, os.WriteFile(dir+"/live-hits.json", data, 0600))
	}
}
