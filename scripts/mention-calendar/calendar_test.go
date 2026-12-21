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

type stamp struct {
	Source, Day string
	Seq         int
}
type prepared struct {
	Keys   []string
	Cuts   []int
	Claims []stamp
}

// A chain links buckets, never the individual real-world events.
// Distinct claims for a single date share a bucket without implying an order.
func (g *graph) buckets(kind string, keys []string, groups map[string][]stamp) [][]string {
	prev, first := "", ""
	nodes := map[storage.NodeID]string{}
	for _, key := range keys {
		id := g.id()
		node := storage.NodeID(id)
		g.node(node, "Calendar", props{"axis": kind, "key": key})
		g.add(edge(id, node, node, kind, props{"key": key}))
		nodes[endpoint(id)] = id
		if first == "" {
			first = id
		} else {
			g.link(prev, id, "NEXT_"+kind, nil)
		}
		prev = id
		for _, r := range groups[key] {
			g.link(r.Source, id, "IN_"+kind, props{"source": r.Source, "seq": int64(r.Seq)})
		}
	}
	var output [][]string
	for current := first; current != ""; {
		require(len(output) < len(keys))
		e, err := g.g.GetEdge(ctx, storage.EdgeID(current))
		check(err)
		key := keys[len(output)]
		require(e.Type == kind && e.Properties["key"] == key)
		members, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(current), Types: []string{"IN_" + kind}, Direction: storage.AdjacentIncoming})
		check(err)
		require(len(members) == len(groups[key]))
		slices.SortFunc(members, func(x, y *storage.Edge) int { return int(x.Properties["seq"].(int64) - y.Properties["seq"].(int64)) })
		ids := make([]string, len(members))
		for j, m := range members {
			want := groups[key][j]
			ids[j] = m.Properties["source"].(string)
			require(m.StartNode == endpoint(ids[j]) && ids[j] == want.Source && m.Properties["seq"] == int64(want.Seq))
		}
		output = append(output, ids)
		next, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(current), Types: []string{"NEXT_" + kind}, Direction: storage.AdjacentOutgoing})
		check(err)
		current = ""
		if len(next) > 0 {
			require(len(next) == 1)
			current = nodes[next[0].EndNode]
			require(current != "")
		}
	}
	require(len(output) == len(keys))
	return output
}

func calendar(in input, p prepared) (props, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0 && len(in.Reports) == len(p.Keys) && p.Cuts[0] == 0)
	events, days := map[string][]stamp{}, map[string][]stamp{}
	var order, dates []string
	for i, key := range p.Keys {
		require(in.Reports[i].ID == key)
		if len(order) < len(p.Cuts) && p.Cuts[len(order)] == i {
			order = append(order, key)
		}
		last := order[len(order)-1]
		events[last] = append(events[last], stamp{Source: key, Seq: i})
	}
	require(len(order) == len(p.Cuts))
	for _, s := range p.Claims {
		if days[s.Day] == nil {
			dates = append(dates, s.Day)
		}
		days[s.Day] = append(days[s.Day], s)
	}
	slices.Sort(dates)
	episodes := g.buckets("EPISODE", order, events)
	claims := g.buckets("DAY", dates, days)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	var answers []props
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	return props{"scope": in.Scope, "episodes": episodes, "dates": dates, "claims": claims, "answers": answers}, c["cardinality"].(int)
}

func TestCalendar(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "calendar", "*.json"))
	check(err)
	require(len(files) == 100)
	f, err := os.OpenFile(filepath.Join(dir, "native.jsonl"), os.O_CREATE|os.O_WRONLY|os.O_EXCL, 0600)
	check(err)
	defer f.Close()
	total, holds, episodes, days := 0, 0, 0, 0
	for _, path := range files {
		name := filepath.Base(path)
		var p prepared
		var in input
		readFixture(dir, "calendar/"+name, &p)
		readFixture(dir, "input/"+name, &in)
		r, n := calendar(in, p)
		total += len(p.Keys)
		holds += n
		episodes += len(p.Cuts)
		days += len(p.Claims)
		check(json.NewEncoder(f).Encode(r))
	}
	require(holds == 57 && total == 163559)
	t.Logf("reports=%d held=%d segments=%d dated claims=%d", total, holds, episodes, days)
}
