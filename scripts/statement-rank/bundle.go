// Offline support-set projection. This store contains claims and proposed
// explanations only. The travel solver independently checks each conclusion.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"slices"

	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type request struct {
	Reports []string
	Groups  map[string][][]string
	Remove  []string
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}

const supports = "SUPPORTED_BY"
const needs = "REQUIRES"

func edge(ctx context.Context, g storage.Engine, k string, kind string, count int) {
	a, b := storage.NodeID("a"+k), storage.NodeID("b"+k)
	for _, n := range []storage.NodeID{a, b} {
		_, err := g.CreateNode(ctx, &storage.Node{ID: n, Labels: []string{"Evidence"}})
		check(err)
	}
	check(g.CreateEdge(ctx, &storage.Edge{ID: storage.EdgeID(k), StartNode: a, EndNode: b, Type: kind, Properties: map[string]any{"required": int64(count)}}))
}

func project(ctx context.Context, g storage.Engine, kind, id, from, to string) {
	l := edgelink.Link{ID: storage.EdgeID(id), Type: kind, From: storage.EdgeID(from), To: storage.EdgeID(to)}
	check(l.Create(ctx, g))
}

// Count distinct visible support claims against the original required count.
// The count is fixed when the solver emits the group, before any withdrawals.
func surviving(ctx context.Context, g storage.Engine, key string) map[string][]string {
	alternatives, err := edgelink.Read(ctx, g, storage.EdgeID(key), supports, false)
	check(err)
	out := map[string][]string{}
	for _, alt := range alternatives {
		group := alt.Target
		req, err := edgelink.Read(ctx, g, group.ID, needs, false)
		check(err)
		ids := []string{}
		for _, p := range req {
			if p.Target.Type != "REPORT" || p.Target.ID == storage.EdgeID(key) {
				panic("invalid membership")
			}
			ids = append(ids, string(p.Target.ID))
		}
		slices.Sort(ids)
		ids = slices.Compact(ids)
		if int64(len(ids)) == group.Properties["required"].(int64) {
			out[string(group.ID)] = ids
		}
	}
	return out
}

func run(r request) map[string]map[string][]string {
	ctx := context.Background()
	owner := storage.NewMemoryEngine()
	defer func() { check(owner.Close()) }()
	g := storage.NewNamespacedEngine(owner, "study")
	for _, name := range r.Reports {
		edge(ctx, g, name, "REPORT", 0)
	}
	for _, name := range r.Reports {
		for i, group := range r.Groups[name] {
			id := fmt.Sprintf("g-%s-%d", name, i)
			edge(ctx, g, id, "EXPLANATION", len(group))
			project(ctx, g, supports, "s-"+id, name, id)
			for j, k := range group {
				project(ctx, g, needs, fmt.Sprintf("n-%s-%d", id, j), id, k)
			}
		}
	}
	for _, name := range r.Remove {
		check(g.DeleteEdge(ctx, storage.EdgeID(name)))
	}
	result := map[string]map[string][]string{}
	for _, k := range r.Reports {
		if !slices.Contains(r.Remove, k) {
			result[k] = surviving(ctx, g, k)
		}
	}
	return result
}

func main() {
	var batch []request
	check(json.NewDecoder(os.Stdin).Decode(&batch))
	enc := json.NewEncoder(os.Stdout)
	for _, req := range batch {
		check(enc.Encode(run(req)))
	}
}
