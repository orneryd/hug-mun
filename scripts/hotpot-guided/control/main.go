// Research only. Run against the pinned NornicDB module as described in replay.sh.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"math"
	"os"
	"slices"
	"sort"
	"time"

	"github.com/orneryd/nornicdb/pkg/auth"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/simd"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type ID = storage.NodeID
type props = map[string]any

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func open(path string) *os.File { f, e := os.Open(path); check(e); return f }
func read(path string, v any)   { f := open(path); defer f.Close(); check(json.NewDecoder(f).Decode(v)) }
func out(path string) (*json.Encoder, func()) {
	f, err := os.Create(path)
	check(err)
	return json.NewEncoder(f), func() { check(f.Close()) }
}

var zero = time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC)

func stamp(n int) time.Time { return zero.Add(time.Duration(n) * time.Minute) }

var admin = context.Background()

const db = "study"

func principal(role string) *auth.FineGrainedRequest {
	defs := []auth.FineGrainedEntitlement{
		{ID: "db", Action: "database.access", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedDatabase}},
		{ID: "pages", Action: "graph.node.traverse", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedNode, Types: []string{"Page"}}},
		{ID: "fields", Action: "graph.node.property.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedNode, Types: []string{"Page"}}},
		{ID: "vec", Action: "graph.node.embedding.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedNode, Types: []string{"Page"}}},
		{ID: "links", Action: "graph.relationship.traverse", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Types: []string{"LINKS_TO", "TRACK", "FITS", "OTHER", "CANDIDATE", "MENTIONS"}}},
		{ID: "bounds", Action: "graph.relationship.property.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Properties: []string{"lo", "hi"}}},
		{ID: "lo", Action: "graph.relationship.property.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Properties: []string{"lo"}}},
		{ID: "restricted", Action: "graph.relationship.traverse", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Types: []string{"STAFF"}}},
	}
	policy, e := auth.CompileFineGrainedPolicy(auth.GraphFineGrainedActions(), auth.FineGrainedCatalog{Definitions: defs, Assignments: map[string][]string{
		"reader": {"db", "pages", "fields", "vec", "links", "bounds"},
		"blind":  {"db", "pages", "fields", "links", "lo"},
		"staff":  {"db", "pages", "fields", "vec", "links", "bounds", "restricted"},
		"text":   {"db", "pages", "fields", "links", "bounds"},
	}})
	check(e)
	return &auth.FineGrainedRequest{Access: policy.ForRoles([]string{role}), DatabaseID: func(string) string { return "study-id" }, Fingerprint: "study-" + role}
}

type feature struct {
	text          string
	heading, body []float32
}
type session struct {
	ctx      context.Context
	view     storage.Engine
	svc      *search.Service
	features map[ID]feature
}

func admit(r *auth.FineGrainedRequest, store storage.Engine, svc *search.Service) (session, error) {
	if r == nil || !r.CanAccessDatabase(db) {
		return session{}, auth.ErrFineGrainedForbidden
	}
	return session{auth.WithFineGrainedRequest(admin, r), r.Graph(store, db), svc, nil}, nil
}
func caller(role string, g storage.Engine, s *search.Service) session {
	v, e := admit(principal(role), g, s)
	check(e)
	return v
}
func put(g storage.Engine, n *storage.Node) { _, e := g.CreateNode(admin, n); check(e) }
func link(g storage.Engine, id string, a, b ID, kind string, lo, hi int, key string) error {
	return g.CreateEdge(admin, &storage.Edge{ID: storage.EdgeID(id), Type: kind, StartNode: a, EndNode: b, Properties: props{"lo": stamp(lo), "hi": stamp(hi), "key": key}})
}

// This fixture requires both bounds, including the upper bound. A projected-away
// property cannot accidentally be treated as an unbounded interval.
func active(p props, at time.Time) bool {
	a, b, end, ok := storage.ReadTemporalBounds(p["lo"], p["hi"])
	return ok && end && !a.IsZero() && storage.TemporalIntervalsOverlap(a, b, true, at, at.Add(time.Nanosecond), true)
}

type stats struct{ Calls, Rows, Excluded int }

func (s session) next(id ID, at time.Time, types []string, st *stats) []ID {
	if id == "" || len(types) == 0 {
		panic("missing hop specification")
	}
	es, e := s.view.ReadAdjacentEdges(s.ctx, storage.AdjacentEdgeRead{Node: id, Direction: storage.AdjacentOutgoing, Types: types})
	check(e)
	st.Calls++
	st.Rows += len(es)
	v := []ID{}
	for _, edge := range es {
		if edge.StartNode != id || !slices.Contains(types, edge.Type) {
			panic("invalid directed expansion")
		}
		if !active(edge.Properties, at) {
			st.Excluded++
			continue
		}
		v = append(v, edge.EndNode)
	}
	slices.Sort(v)
	return slices.Compact(v)
}

type order map[ID]int

func positions(ids []ID) order {
	p := order{}
	for i, id := range ids {
		p[id] = i + 1
	}
	return p
}
func (p order) rank(id ID) int {
	if p[id] == 0 {
		return 101
	}
	return p[id]
}
func (p order) sort(ids []ID) {
	sort.Slice(ids, func(i, j int) bool {
		a, b := ids[i], ids[j]
		if p.rank(a) == p.rank(b) {
			return a < b
		}
		return p.rank(a) < p.rank(b)
	})
}

type ranking struct {
	Base, Fields     []ID
	BM, Dense, Voted int
}

func (s session) rank(text string, q []float32) ranking {
	o := search.DefaultSearchOptions()
	o.Limit = 100
	o.MinRRFScore = 0
	o.RRFK = 60
	floor := -1.
	o.MinSimilarity = &floor
	response, e := s.svc.Search(s.ctx, text, q, o)
	check(e)
	var r ranking
	base := map[ID]float64{}
	extra := map[ID]float64{}
	for _, hit := range response.Results {
		id := hit.NodeID
		if id == "" {
			id = ID(hit.ID)
		}
		n, e := s.view.GetNode(s.ctx, id)
		check(e)
		if _, ok := base[id]; ok {
			panic("duplicate")
		}
		r.Base = append(r.Base, id)
		base[id] = hit.RRFScore
		if hit.BM25Rank > 0 {
			r.BM++
		}
		if hit.VectorRank > 0 {
			r.Dense++
		}
		if _, ok := n.Properties["content"].(string); !ok {
			continue
		}
		f, ok := s.features[id]
		if !ok || len(n.ChunkEmbeddings) != 1 || f.text != n.Properties["content"] {
			continue
		}
		a, b := f.heading, f.body
		if len(a) != len(q) || len(b) != len(q) {
			continue
		}
		u, v := float64(simd.DotProduct(q, a)), float64(simd.DotProduct(q, b))
		extra[id] = v + (u-v)/(1+math.Exp(10*(v-u)))
	}
	sortscore := func(list []ID, sc map[ID]float64) {
		sort.Slice(list, func(i, j int) bool {
			x, y := list[i], list[j]
			if sc[x] == sc[y] {
				return x < y
			}
			return sc[x] > sc[y]
		})
	}
	r.Voted = len(extra)
	r.Fields = slices.Clone(r.Base)
	// Do not penalize records just because an auxiliary field was masked.
	if len(extra) > 0 && len(extra) == len(base) {
		sortscore(r.Fields, extra)
		for i, id := range r.Fields {
			base[id] += 1 / (60 + float64(i+1))
		}
		sortscore(r.Fields, base)
	}
	return r
}

type pair struct{ Via, End ID }
type walk struct {
	First []ID
	Via   map[ID][]ID
	Best  pair
	Work  stats
}

func (s session) walk(root ID, at time.Time, types [2][]string, p order, width int) walk {
	return s.expand(root, at, types, p, width, true)
}
func (s session) expand(root ID, at time.Time, types [2][]string, p order, width int, excludeDirect bool) walk {
	var w walk
	w.Via = map[ID][]ID{}
	if width <= 0 || width > 32 {
		panic("invalid width")
	}
	_, e := s.view.GetNode(s.ctx, root)
	if errors.Is(e, storage.ErrNotFound) {
		return w
	}
	check(e)
	first := s.next(root, at, types[0], &w.Work)
	p.sort(first)
	skip := map[ID]bool{root: true}
	for _, k := range first {
		if excludeDirect {
			skip[k] = true
		}
	}
	for _, k := range first {
		if k == root {
			continue
		}
		if len(w.First) == width {
			break
		}
		w.First = append(w.First, k)
		next := s.next(k, at, types[1], &w.Work)
		next = slices.DeleteFunc(next, func(x ID) bool { return skip[x] })
		p.sort(next)
		next = next[:min(len(next), 32)]
		w.Via[k] = next
		if len(next) > 0 && (w.Best.End == "" || p.rank(next[0]) < p.rank(w.Best.End)) {
			w.Best = pair{k, next[0]}
		}
	}
	return w
}
func main() {
	check(os.Setenv("NORNICDB_VECTOR_CPU_BRUTE_MAX_N", "20000"))
	controls()
	police()
}
