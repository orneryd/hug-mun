// One ephemeral NornicDB per question. No reference labels enter this process.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"slices"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any
type report struct {
	ID, Text string
	Turn     int
	Vector   []float32
}
type request struct {
	Query           string
	Vector          []float32
	Reports         []report
	Links, Adjacent [][2]string
	Cut             int
}
type response struct {
	Flat, Joint, Destination, Recent []string
	Checked                          int
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func require(ok bool) {
	if !ok {
		panic("invalid graph or result")
	}
}
func instant(turn int) string { return time.Unix(1704067200+int64(turn), 0).UTC().Format(time.RFC3339) }
func run(r request) response {
	ctx := context.Background()
	owner := storage.NewMemoryEngine()
	defer func() { must(owner.Close()) }()
	g := storage.NewNamespacedEngine(owner, "blind")
	exec := cypher.NewStorageExecutor(g)
	dims := len(r.Vector)
	require(dims > 0 && len(r.Reports) <= 100 && len(r.Reports) > 0)
	svc := search.NewService(g, dims, nil)
	defer func() { must(svc.Close()) }()
	exec.SetSearchService(svc)
	nodes := make([]*storage.Node, 0, 2*len(r.Reports))
	edges := make([]*storage.Edge, 0, len(r.Reports))
	turns := map[string]int{}
	for _, row := range r.Reports {
		require(row.ID != "" && turns[row.ID] == 0 && row.Turn > 0 && row.Turn <= r.Cut && len(row.Vector) == dims)
		turns[row.ID] = row.Turn
		a, b := storage.NodeID(row.ID), storage.NodeID("body-"+row.ID)
		nodes = append(nodes, &storage.Node{ID: a, Labels: []string{"Report"}, Properties: props{"title": row.ID, "content": row.Text}, ChunkEmbeddings: [][]float32{row.Vector}}, &storage.Node{ID: b, Labels: []string{"Source"}})
		edges = append(edges, &storage.Edge{ID: storage.EdgeID("claim-" + row.ID), StartNode: a, EndNode: b, Type: "ASSERTS"})
	}
	err := g.BulkCreateNodes(ctx, nodes)
	must(err)
	must(g.BulkCreateEdges(ctx, edges))
	for _, kind := range []string{"CANDIDATE", "ADJACENT"} {
		links := r.Links
		if kind == "ADJACENT" {
			links = r.Adjacent
		}
		for i, p := range links {
			require(turns[p[0]] > turns[p[1]] && turns[p[1]] > 0)
			l := edgelink.Link{ID: storage.EdgeID(fmt.Sprint(kind, i)), Type: kind, From: storage.EdgeID("claim-" + p[0]), To: storage.EdgeID("claim-" + p[1]), Properties: props{"validFrom": instant(turns[p[0]]), "validTo": instant(r.Cut + 1)}}
			must(l.Create(ctx, g))
		}
	}
	must(svc.BuildIndexes(ctx))
	values := make([]any, dims)
	for i, v := range r.Vector {
		values[i] = float64(v)
	}
	var res response
	get := func(kind string, joint bool) []string {
		req := props{"query": r.Query, "types": []any{"Report"}, "limit": int64(100), "minRRFScore": 0.0, "embedding": values}
		if kind != "" {
			req["guided"] = props{"type": kind, "pool": int64(100), "width": int64(32), "joint": joint, "fields": false, "asOf": instant(r.Cut)}
		}
		rows, e := exec.Execute(ctx, "CALL db.retrieve($req) YIELD node RETURN node.title AS id", props{"req": req})
		must(e)
		keys := []string{}
		for _, row := range rows.Rows {
			k := row[0].(string)
			require(turns[k] > 0 && !slices.Contains(keys, k))
			keys = append(keys, k)
		}
		if kind != "" && len(keys) > 0 {
			require(len(keys) >= 2 && turns[keys[0]] > turns[keys[1]])
			paths, e := edgelink.Read(ctx, g, storage.EdgeID("claim-"+keys[0]), kind, false)
			must(e)
			valid := false
			for _, path := range paths {
				if path.Target.ID == storage.EdgeID("claim-"+keys[1]) {
					valid = true
				}
			}
			require(valid)
			res.Checked++
			require(len(keys) == len(res.Flat))
			for _, k := range keys {
				require(slices.Contains(res.Flat, k))
			}
		}
		return keys
	}
	res.Flat = get("", false)
	res.Joint = get("CANDIDATE", true)
	res.Destination = get("CANDIDATE", false)
	res.Recent = get("ADJACENT", true)
	return res
}
func main() {
	require(os.Getenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED") == "true")
	dec, enc := json.NewDecoder(os.Stdin), json.NewEncoder(os.Stdout)
	for {
		var r request
		if err := dec.Decode(&r); err == io.EOF {
			return
		} else {
			must(err)
		}
		must(enc.Encode(run(r)))
	}
}
