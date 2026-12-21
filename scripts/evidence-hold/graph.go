// Research replay. One isolated, single-writer graph per conversation.
// Only a provisional record pointer is exclusive. Reports always coexist.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"slices"
	"sort"
	"strconv"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any
type field struct{ Key, Value, Lo, Hi string }
type report struct {
	ID, Text string
	Fields   []field
}
type question struct {
	Text string
	Base []string
}
type input struct {
	Scope     string
	Lookup    string
	Reports   []report
	Questions []question
}

var ctx = context.Background()

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func require(b bool) {
	if !b {
		panic("broken replay invariant")
	}
}
func endpoint(id string) storage.NodeID { return storage.EdgeEndpointID(storage.EdgeID(id)) }
func edge(id string, a, b storage.NodeID, t string, p props) *storage.Edge {
	return &storage.Edge{ID: storage.EdgeID(id), StartNode: a, EndNode: b, Type: t, Properties: p}
}

type graph struct {
	g   storage.Engine
	seq int
}

func (g *graph) id() string { g.seq++; return fmt.Sprintf("r-%d", g.seq) }
func (g *graph) node(id storage.NodeID, label string, p props) {
	_, err := g.g.CreateNode(ctx, &storage.Node{ID: id, Labels: []string{label}, Properties: p})
	check(err)
}
func (g *graph) add(e *storage.Edge)          { check(g.g.CreateEdge(ctx, e)) }
func (g *graph) link(a, b, t string, p props) { g.add(edge(g.id(), endpoint(a), endpoint(b), t, p)) }

type review func(string, string, string, string) string

func (g *graph) ingest(in input, advise review) props {
	ex := cypher.NewStorageExecutor(g.g)
	for _, q := range []string{"CREATE CONSTRAINT single FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1", "CREATE CONSTRAINT periods FOR ()-[r:STATE]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.slot"} {
		_, err := ex.Execute(ctx, q, nil)
		check(err)
	}
	previous := ""
	slots := map[string]storage.NodeID{}
	type claim struct {
		id, source string
		f          field
	}
	active := map[string][]claim{}
	counts := props{"scope": in.Scope, "reports": len(in.Reports)}
	card, temporal, repeats, first := 0, 0, 0, 0
	for j, r := range in.Reports {
		n := storage.NodeID(r.ID)
		g.node(n, "Source", props{"record": j + 1})
		g.add(edge(r.ID, n, n, "REPORT", props{"content": r.Text, "position": j + 1}))
		if previous != "" {
			g.link(previous, r.ID, "NEXT", nil)
		}
		previous = r.ID
		for _, f := range r.Fields {
			slot, ok := slots[f.Key]
			if !ok {
				slot = storage.NodeID(g.id())
				slots[f.Key] = slot
				g.node(slot, "Slot", props{"key": f.Key})
			}
			id := g.id()
			p := props{"value": f.Value, "slot": f.Key, "lo": f.Lo, "hi": f.Hi, "record": j + 1, "status": "proposed"}
			g.add(edge(id, n, slot, "CLAIM", p))
			g.link(r.ID, id, "SUPPORTS", nil)
			kind := "CURRENT"
			if f.Lo != "" || f.Hi != "" {
				require(f.Lo != "" && f.Hi != "" && f.Lo < f.Hi)
				kind = "STATE"
			}
			key := kind + ":" + f.Key
			var old claim
			for _, c := range active[key] {
				if kind == "CURRENT" || c.f.Lo < f.Hi && f.Lo < c.f.Hi {
					old = c
					break
				}
			}
			if old.id != "" && old.f == f {
				g.link(id, old.id, "REPEATS", nil)
				repeats++
				continue
			}
			attempt := edge(g.id(), slot, n, kind, p)
			err := g.g.CreateEdge(ctx, attempt)
			if err == nil {
				require(old.id == "")
				active[key] = append(active[key], claim{id, r.ID, f})
				first++
				continue
			}
			var v *storage.ConstraintViolationError
			if !errors.As(err, &v) || old.id == "" {
				panic(err)
			}
			switch v.Type {
			case storage.ConstraintCardinality:
				require(kind == "CURRENT")
				card++
			case storage.ConstraintTemporal:
				require(kind == "STATE")
				temporal++
			default:
				panic(err)
			}
			_, e := g.g.GetEdge(ctx, attempt.ID)
			require(errors.Is(e, storage.ErrNotFound))
			// A proposal is never authorized to overrule the stored record.
			g.link(id, old.id, "CHALLENGES", props{"record": j + 1, "reason": string(v.Type), "status": "held", "lo": f.Lo, "hi": f.Hi})
			advice := advise(f.Key, old.f.Value, f.Value, string(v.Type))
			g.link(r.ID, old.source, "DISPUTES", props{"record": j + 1, "reason": string(v.Type), "advice": advice, "decision": "held", "slot": f.Key})
			g.add(edge(g.id(), slot, n, "HOLD", props{"record": j + 1, "claim": id, "prior": old.id, "advice": advice}))
			prior, e := g.g.GetEdge(ctx, storage.EdgeID(old.id))
			check(e)
			require(prior.Properties["value"] == old.f.Value)
			require(g.value(slot, kind) == "")
		}
	}
	counts["cardinality"] = card
	counts["overlap"] = temporal
	counts["repeat"] = repeats
	counts["first"] = first
	if in.Lookup != "" {
		slot, ok := slots[in.Lookup]
		require(ok)
		counts["current"] = g.value(slot, "CURRENT")
		counts["interval"] = g.value(slot, "STATE")
	}
	return counts
}
func (g *graph) value(slot storage.NodeID, kind string) string {
	rows, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: slot, Types: []string{"HOLD", kind}})
	check(err)
	value := ""
	for _, r := range rows {
		if r.Type == "HOLD" || value != "" {
			return ""
		}
		value = r.Properties["value"].(string)
	}
	return value
}
func unique(a, b []string) []string {
	seen := map[string]bool{}
	out := []string{}
	for _, list := range [][]string{a, b} {
		for _, id := range list {
			if !seen[id] {
				out = append(out, id)
				seen[id] = true
			}
		}
	}
	return out
}
func (g *graph) answer(svc *search.Service, q question) props {
	run := func(start string) []string {
		opts := search.DefaultSearchOptions()
		opts.Relationships = true
		opts.Limit = 100
		opts.Types = []string{"REPORT"}
		if start != "" {
			v, err := search.ParseGuidedTraversal(props{"type": "NEXT", "direction": "both", "startId": storage.RelationshipElementID("trial", storage.EdgeID(start)), "maxDepth": 3, "width": 32, "pool": 100}, 100)
			check(err)
			opts.Guided = v
		}
		resp, err := svc.Search(ctx, q.Text, nil, opts)
		check(err)
		var result []string
		for _, h := range resp.Results {
			require(h.Relationship != nil && h.Relationship.Type == "REPORT")
			result = append(result, string(h.Relationship.ID))
		}
		return result
	}
	pool := run("")
	wide := unique(q.Base, pool)
	votes := map[string]int{}
	var reached []string
	for _, start := range q.Base[:min(4, len(q.Base))] {
		for _, id := range run(start) {
			require(slices.Contains(pool, id))
			votes[id]++
			reached = append(reached, id)
		}
	}
	tie := slices.Clone(q.Base)
	sort.SliceStable(tie, func(i, j int) bool { return votes[tie[i]] >= 2 && votes[tie[j]] < 2 })
	guided := unique(q.Base, reached)
	before := len(guided)
	held := []string{}
	pairs := [][]string{}
	visited := map[storage.EdgeID]bool{}
	for i := 0; i < len(guided); i++ {
		es, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(guided[i]), Direction: storage.AdjacentBoth, Types: []string{"DISPUTES"}})
		check(err)
		for _, e := range es {
			if visited[e.ID] {
				continue
			}
			visited[e.ID] = true
			a, ok := storage.ParseEdgeEndpointID(e.StartNode)
			require(ok)
			b, ok := storage.ParseEdgeEndpointID(e.EndNode)
			require(ok)
			pair := []string{string(a), string(b)}
			held = unique(held, pair)
			pairs = append(pairs, pair)
			guided = unique(guided, pair)
		}
	}
	return props{"base": q.Base, "guided": guided, "wide": wide, "tie": tie, "held": held, "pairs": pairs, "reached": len(votes), "before": before}
}
func run(in input, advise review) props {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	out := g.ingest(in, advise)
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	var rows []props
	for _, q := range in.Questions {
		rows = append(rows, g.answer(svc, q))
	}
	out["answers"] = rows
	return out
}
func main() {
	check(os.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true"))
	w := json.NewEncoder(os.Stdout)
	rd := bufio.NewScanner(os.Stdin)
	for _, f := range os.Args[1:] {
		var data input
		raw, err := os.ReadFile(f)
		check(err)
		check(json.Unmarshal(raw, &data))
		result := run(data, func(slot, old, new, why string) string {
			check(w.Encode(props{"ask": []string{slot, old, new, why}}))
			require(rd.Scan())
			reply, err := strconv.ParseBool(rd.Text())
			check(err)
			if reply {
				return "possible revision"
			}
			return "insufficient"
		})
		check(w.Encode(result))
	}
}
