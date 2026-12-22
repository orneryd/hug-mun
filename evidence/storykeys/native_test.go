//go:build storykeys

package storykeys

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
	lc "github.com/orneryd/nornicdb/pkg/storage/logicalcursor"
)

type props = map[string]any
type stream struct {
	scope  lc.Scope
	ledger *lc.Ledger
	links  []*storage.Edge
}
type graph struct {
	db      *storage.NamespacedEngine
	exec    *cypher.StorageExecutor
	streams map[string]*stream
	ctx     context.Context
	vectors map[string][]float32
	trace   *os.File
}

func (g *graph) run(q string, p props) [][]any {
	v, e := g.exec.Execute(g.ctx, q, p)
	if e != nil {
		panic(fmt.Sprintf("%s: %v", q, e))
	}
	log := props{"cypher": q, "params": p, "columns": v.Columns, "rows": v.Rows}
	_, e = fmt.Fprintln(g.trace, encode(log))
	must(e)
	return v.Rows
}
func (g *graph) node(id, label string, values props, vec []float32, svc *search.Service) {
	n := &storage.Node{ID: storage.NodeID(id), Labels: []string{label}, Properties: values}
	if vec != nil {
		n.ChunkEmbeddings = [][]float32{vec}
	}
	_, e := g.db.CreateNode(g.ctx, n)
	must(e)
	if vec != nil {
		must(svc.IndexNode(n))
	}
}
func (g *graph) edge(e *storage.Edge) { must(g.db.CreateEdge(g.ctx, e)) }
func build(t *testing.T, dir, name string, rows []passage, reports []report) *graph {
	return buildStreams(t, dir, name, rows, reports, func(string) string { return "SHARES_TOPIC" })
}

func buildStreams(t *testing.T, dir, name string, rows []passage, reports []report, adjacency func(string) string) *graph {
	mem, e := storage.NewBadgerEngine(t.TempDir())
	must(e)
	t.Cleanup(func() { must(mem.Close()) })
	db := storage.NewNamespacedEngine(mem, strings.ToLower(name))
	svc := search.NewService(db, 1024, nil)
	t.Cleanup(func() { svc.Close() })
	ex := cypher.NewStorageExecutor(db)
	ex.SetSearchService(svc)
	trace, e := os.Create(filepath.Join(dir, name+".trace"))
	must(e)
	t.Cleanup(func() { must(trace.Close()) })
	g := &graph{db, ex, map[string]*stream{}, t.Context(), nil, trace}
	load(dir, "vectors.json", &g.vectors)
	// Seal typed original records before writing nodes or links.
	groups := map[string][]report{}
	for _, v := range reports {
		groups[v.Claim.Entity] = append(groups[v.Claim.Entity], v)
	}
	var entities []string
	for key, rs := range groups {
		entities = append(entities, key)
		var receipts []lc.Receipt
		for _, r := range rs {
			receipts = append(receipts, lc.Admit(storage.EdgeID(r.Claim.ID), r.Passage.Tick, encode(r)))
		}
		s := lc.Scope{Database: db.Namespace(), Stream: key, Revision: hash([]byte(encode(rs))), Principal: "isolated-reader"}
		ledger, err := lc.Seal(s, receipts)
		must(err)
		g.streams[key] = &stream{scope: s, ledger: ledger}
	}
	slices.Sort(entities)
	for i, p := range rows {
		if p.Speaker == "assistant" {
			continue
		}
		vector := g.vectors[p.SHA256]
		if len(vector) != 1024 {
			panic("missing vector")
		}
		v := props{"key": p.Key, "content": p.Text, "tick": p.Tick, "scope": name, "replyKey": "", "reply": "", "replyTick": int64(0)}
		if i+1 < len(rows) && rows[i+1].Speaker == "assistant" {
			v["replyKey"], v["reply"], v["replyTick"] = rows[i+1].Key, encode(rows[i+1]), rows[i+1].Tick
		}
		g.node(p.Key, "Passage", v, vector, svc)
	}
	for _, key := range entities {
		s := g.streams[key]
		id := storage.NodeID("topic/" + key)
		g.node(string(id), "Topic", props{"key": key}, nil, svc)
		start, end := lc.Markers(s.scope)
		g.edge(&storage.Edge{ID: start, Type: "START", StartNode: id, EndNode: id})
		g.edge(&storage.Edge{ID: end, Type: "END", StartNode: id, EndNode: id})
		prev := start
		var last storage.NodeID
		for _, r := range groups[key] {
			m := r.Claim
			rid := storage.EdgeID(m.ID)
			src := storage.NodeID(m.Source)
			g.edge(&storage.Edge{ID: rid, StartNode: id, EndNode: src, Type: "REPORT", Properties: props{
				"cid": m.ID, "event": m.Event, "role": m.Role, "stamp": stamp(m), "recorded": r.Passage.Tick, "content": encode(r)}})
			s.links = append(s.links, lc.Link(s.scope, prev, rid))
			if last != "" && src != last {
				g.edge(&storage.Edge{ID: "step/" + rid, StartNode: last, EndNode: src, Type: adjacency(key)})
			}
			if m.Target != "" {
				g.edge(&storage.Edge{ID: "reference/" + rid, Type: "REFERS_TO", StartNode: storage.EdgeEndpointID(rid), EndNode: storage.EdgeEndpointID(storage.EdgeID(m.Target)), Properties: props{"kind": m.Link}})
			}
			prev, last = rid, src
		}
		s.links = append(s.links, lc.Link(s.scope, prev, end))
		for _, link := range s.links {
			g.edge(link)
		}
	}
	return g
}
func (g *graph) open(entity string, cutoff int64) *lc.Cursor {
	s := g.streams[entity]
	if s == nil {
		panic("scope unavailable")
	}
	c, e := lc.Open(g.ctx, g.db, s.scope, s.ledger, cutoff, func(_ context.Context, v lc.Scope, _ *storage.Edge) bool { return v == s.scope })
	must(e)
	return c
}
func read(c *lc.Cursor, ctx context.Context) []report {
	defer c.Close()
	var out []report
	for {
		r, state, e := c.Next(ctx)
		must(e)
		if state == lc.Complete {
			break
		}
		if state != lc.More || r == nil {
			panic("no seal")
		}
		var v report
		must(json.Unmarshal([]byte(r.Content), &v))
		if string(r.ID) != v.Claim.ID || r.Recorded != v.Passage.Tick {
			panic("cursor mismatch")
		}
		out = append(out, v)
	}
	return out
}
