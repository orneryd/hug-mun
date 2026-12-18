// Command questionprobe runs the three Lean-selected reads in isolated stores.
package main

import (
	"context"
	_ "embed"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

//go:embed events.cypher
var events string

//go:embed reports.cypher
var reports string

//go:embed count.cypher
var count string

const candidates = `CALL db.retrieve({
 query:$query, embedding:$embedding, types:['Entity'], filters:{scope:$scope},
 limit:24, candidateTarget:96, adaptiveOverfetch:false, rrfK:60,
 vectorWeight:1.0, bm25Weight:1.0, minSimilarity:0.0, minRRFScore:0.0,
 failClosed:true, fallbackEnabled:false, rerankEnabled:false
}) YIELD node, search_method, fallback_triggered
RETURN node.key, search_method, fallback_triggered`

type claim struct {
	Key, Source, Kind, Val string
	Turn, Pos, Day, Until  int64
}
type task struct {
	Query, Kind string
	Keys        []string
	Known, Day  int64
}
type data struct {
	Scope    string
	Entities map[string][]float32
	Claims   []claim
	Tasks    []task
}
type result struct {
	Rows [][][]any
	Hits [][][]any
}

func run(ctx context.Context, d data) (result, error) {
	var out result
	mem := storage.NewMemoryEngine()
	defer mem.Close()
	s := storage.NewNamespacedEngine(mem, "question")
	exec := cypher.NewStorageExecutor(s)
	stamp := time.Now()
	var nodes []*storage.Node
	var edges []*storage.Edge
	var svc *search.Service
	for k, v := range d.Entities {
		n := &storage.Node{ID: storage.NodeID("p/" + k), Labels: []string{"Entity"}, Properties: map[string]any{"key": k, "scope": d.Scope, "content": k}, CreatedAt: stamp, UpdatedAt: stamp}
		if len(v) > 0 {
			if len(v) != 2 {
				return out, fmt.Errorf("fixture requires two dimensions")
			}
			if svc == nil {
				svc = search.NewService(s, 2, nil)
				defer svc.Close()
				exec.SetSearchService(svc)
			}
			n.ChunkEmbeddings = [][]float32{v}
			if err := svc.IndexNode(n); err != nil {
				return out, err
			}
		}
		nodes = append(nodes, n)
	}
	for i, a := range d.Claims {
		if _, ok := d.Entities[a.Key]; !ok || a.Source == "" {
			return out, fmt.Errorf("missing subject or source")
		}
		p := map[string]any{"source": a.Source, "turn": a.Turn, "pos": a.Pos, "val": a.Val, "kind": a.Kind}
		if a.Day > 0 {
			p["day"] = a.Day
		}
		if a.Until > 0 {
			p["until"] = a.Until
		}
		id := fmt.Sprint(i)
		nodes = append(nodes, &storage.Node{ID: storage.NodeID(id), Labels: []string{"Claim"}, Properties: p, CreatedAt: stamp, UpdatedAt: stamp})
		edges = append(edges, &storage.Edge{ID: storage.EdgeID("a" + id), StartNode: storage.NodeID("p/" + a.Key), EndNode: storage.NodeID(id), Type: "ASSERTS", CreatedAt: stamp})
	}
	if err := s.BulkCreateNodes(ctx, nodes); err != nil {
		return out, err
	}
	if err := s.BulkCreateEdges(ctx, edges); err != nil {
		return out, err
	}
	for _, t := range d.Tasks {
		if t.Query != reports && t.Query != events && t.Query != count {
			return out, fmt.Errorf("unknown template")
		}
		keys := []any{}
		for _, k := range t.Keys {
			if svc != nil {
				hits, err := exec.Execute(ctx, candidates, map[string]any{"query": k, "scope": d.Scope, "embedding": []float32{0.6, 0.8}})
				if err != nil {
					return out, err
				}
				out.Hits = append(out.Hits, hits.Rows)
				found := false
				for _, h := range hits.Rows {
					if h[2] != false {
						return out, fmt.Errorf("fallback")
					}
					found = found || h[0] == k
				}
				if !found {
					continue
				}
			}
			keys = append(keys, k)
		}
		if len(keys) != len(t.Keys) || len(keys) == 0 {
			out.Rows = append(out.Rows, nil)
			continue
		}
		r, err := exec.Execute(ctx, t.Query, map[string]any{"scope": d.Scope, "known": t.Known, "day": t.Day, "kind": t.Kind, "keys": keys})
		if err != nil {
			return out, err
		}
		out.Rows = append(out.Rows, r.Rows)
	}
	return out, nil
}

func process(r io.Reader, w io.Writer) error {
	var d data
	if err := json.NewDecoder(r).Decode(&d); err != nil {
		return err
	}
	out, err := run(context.Background(), d)
	if err != nil {
		return err
	}
	return json.NewEncoder(w).Encode(out)
}

func main() {
	if err := process(os.Stdin, os.Stdout); err != nil {
		panic(err)
	}
}
