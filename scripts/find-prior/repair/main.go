// Offline single-writer stress fixture. JSON lines on stdin/stdout form the
// interface to an advisory reviewer. The model cannot issue database writes.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"regexp"
	"strings"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any

var ctx = context.Background()
var input = bufio.NewReader(os.Stdin)
var output = json.NewEncoder(os.Stdout)

func check(e error) {
	if e != nil {
		panic(e)
	}
}
func assert(b bool) {
	if !b {
		panic("invariant failed")
	}
}
func read(v any) { line, e := input.ReadBytes('\n'); check(e); check(json.Unmarshal(line, v)) }
func open(path string) (*storage.BadgerEngine, storage.Engine) {
	db, e := storage.NewBadgerEngine(path)
	check(e)
	return db, storage.NewNamespacedEngine(db, "trial")
}

func node(g storage.Engine, id string, label string, p props, i int) {
	n := &storage.Node{ID: storage.NodeID(id), Labels: []string{label}, Properties: p}
	if label == "Report" {
		n.ChunkEmbeddings = [][]float32{{1, float32(i) * 0.1, 0}}
	}
	_, e := g.CreateNode(ctx, n)
	check(e)
}
func edge(id, a, b, kind string, p props) *storage.Edge {
	return &storage.Edge{ID: storage.EdgeID(id), StartNode: storage.NodeID(a), EndNode: storage.NodeID(b), Type: kind, Properties: p}
}
func query(exec *cypher.StorageExecutor, q string, p props) [][]any {
	r, e := exec.Execute(ctx, q, p)
	check(e)
	return r.Rows
}
func fact(g storage.Engine, id string) *storage.Edge {
	r, e := g.GetEdge(ctx, storage.EdgeID(id))
	check(e)
	return r
}

type amendment struct {
	ID, Subject, Facet, Old, Value, Text  string
	Lo, Hi                                int
	Explicit, Authorized, Second, Pointer bool
}

type claim struct {
	id, subject, facet, value string
	lo, hi                    int
}

func day(d int) string { return fmt.Sprintf("2026-01-%02d", d) }
func (c claim) text() string {
	return fmt.Sprintf("%s %s was %s from Jan %d up to Jan %d.", c.subject, c.facet, c.value, c.lo, c.hi)
}
func (c claim) eligible(a amendment) bool {
	return !a.Pointer && c.subject == a.Subject && c.facet == a.Facet && c.value == a.Old && c.lo <= a.Lo && a.Lo < a.Hi && a.Hi <= c.hi
}
func state(g storage.Engine, v, id, source, value string, lo, hi int) {
	check(g.CreateEdge(ctx, edge(v+id, v, source, "STATE", props{"version": v, "lo": day(lo), "hi": day(hi), "value": value})))
}
func challenge(g storage.Engine, target, kind string) {
	l := edgelink.Link{ID: storage.EdgeID(kind + "-" + target), Type: kind, From: "claim-incoming", To: storage.EdgeID("claim-" + target), Properties: props{"validFrom": day(15), "validTo": day(31)}}
	check(l.Create(ctx, g))
}
func find(g storage.Engine, e *cypher.StorageExecutor, a amendment, cs []claim) ([]string, string) {
	// Rank even when a comparison fails. An unresolved target must still be reviewable.
	var matches []string
	for _, c := range cs {
		if c.eligible(a) {
			matches = append(matches, c.id)
		}
	}
	for _, c := range cs {
		if len(matches) > 0 && os.Getenv("PRIOR_BROAD") != "1" && !c.eligible(a) {
			continue
		}
		if a.Subject == c.subject && a.Facet == c.facet {
			challenge(g, c.id, "CHALLENGES")
		}
	}
	svc := search.NewService(g, 3, nil)
	defer func() { check(svc.Close()) }()
	e.SetSearchService(svc)
	check(svc.BuildIndexes(ctx))
	req := props{"query": a.Text, "types": []any{"Report"}, "embedding": []any{1.0, 0.0, 0.0}, "minRRFScore": 0.0, "limit": int64(2), "guided": props{"type": "CHALLENGES", "joint": true, "asOf": day(15), "fields": false}}
	pair := query(e, "CALL db.retrieve($req) YIELD node RETURN node.title AS id", props{"req": req})
	assert(len(pair) == 2 && pair[0][0] == "incoming")
	best := pair[1][0].(string)
	paths, err := edgelink.Read(ctx, g, "claim-incoming", "CHALLENGES", false)
	check(err)
	for _, p := range paths {
		if string(p.Target.ID) == "claim-"+best {
			return matches, best
		}
	}
	panic("unlinked retrieval")
}
func valueAt(rows []*storage.Edge, d int) string {
	var result string
	for _, r := range rows {
		p := r.Properties
		if p["lo"].(string) <= day(d) && day(d) < p["hi"].(string) {
			assert(result == "")
			result = p["value"].(string)
		}
	}
	assert(result != "")
	return result
}
func spans(g storage.Engine, v string) []*storage.Edge {
	rows, err := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: storage.NodeID(v), Types: []string{"STATE"}})
	check(err)
	return rows
}
func run(root string, a amendment) {
	assert(regexp.MustCompile("^[a-z]+$").MatchString(a.ID))
	path := root + "/" + a.ID
	db, g := open(path)
	e := cypher.NewStorageExecutor(g)
	query(e, "CREATE CONSTRAINT one_current FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1", nil)
	query(e, "CREATE CONSTRAINT valid FOR ()-[r:STATE]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.version", nil)
	for _, id := range []string{"slot", "v1", "v2"} {
		node(g, id, "Timeline", props{}, 0)
	}
	cs := []claim{
		{"other", "Bike Y", "status", "testing", 4, 8},
		{"owner", "Bike X", "owner", "Mara", 4, 8},
		{"earlier", "Bike X", "status", "testing", 2, 4},
		{"past", "Bike X", "status", "testing", 4, 8},
		{"now", "Bike X", "status", "ready", 8, 31},
	}
	if a.Second {
		cs = append(cs, claim{"second", "Bike X", "status", "testing", 4, 8})
	}
	for i, c := range cs {
		node(g, c.id, "Report", props{"title": c.id, "content": c.text(), "received": day(9)}, i)
		node(g, c.id+"-slot", "Mention", props{}, 0)
		check(g.CreateEdge(ctx, edge("claim-"+c.id, c.id, c.id+"-slot", "CLAIMS", props{"subject": c.subject, "facet": c.facet, "value": c.value, "lo": day(c.lo), "hi": day(c.hi)})))
	}
	node(g, "incoming", "Report", props{"title": "incoming", "content": a.Text, "received": day(15)}, len(cs))
	check(g.CreateEdge(ctx, edge("claim-incoming", "incoming", "slot", "CLAIMS", props{"subject": a.Subject, "facet": a.Facet, "lo": day(a.Lo), "hi": day(a.Hi), "value": a.Value, "old": a.Old, "authorized": a.Authorized, "explicit": a.Explicit})))
	neighbors := func(v string) {
		state(g, v, "early", "earlier", "testing", 2, 4)
		state(g, v, "current", "now", "ready", 8, 31)
	}
	neighbors("v1")
	state(g, "v1", "past", "past", "testing", 4, 8)
	check(g.CreateEdge(ctx, edge("live", "slot", "v1", "CURRENT", props{})))
	attempted := edge("attempt", "v1", "incoming", "STATE", props{"version": "v1", "lo": day(a.Lo), "hi": day(a.Hi), "value": a.Value})
	if a.Pointer {
		attempted = edge("attempt", "slot", "v2", "CURRENT", props{})
	}
	err := g.CreateEdge(ctx, attempted)
	var violation *storage.ConstraintViolationError
	if !errors.As(err, &violation) {
		panic(fmt.Sprint("unexpected result ", a.ID, " ", err))
	}
	assert(violation.Type == storage.ConstraintTemporal || violation.Type == storage.ConstraintCardinality)
	absent := func() { _, x := g.GetEdge(ctx, "attempt"); assert(errors.Is(x, storage.ErrNotFound)) }
	absent()
	node(g, "failure", "RejectedWrite", props{"error": err.Error(), "received": day(15), "kind": attempted.Type}, 0)
	check(g.CreateEdge(ctx, edge("failed", "failure", "incoming", "REJECTED", props{})))
	matches, best := find(g, e, a, cs)
	prior, x := g.GetNode(ctx, storage.NodeID(best))
	check(x)
	check(output.Encode(props{"review": a.ID, "incoming": a.Text, "prior": prior.Properties["content"], "error": string(violation.Type)}))
	var vote string
	read(&vote)
	apply := vote == "CORRECT" && a.Authorized && a.Explicit && a.Old != a.Value && len(matches) == 1 && matches[0] == best
	// Scope of this control is revision of a historical segment. The open/current segment is protected.
	var old *storage.Edge
	for _, row := range spans(g, "v1") {
		if string(row.EndNode) == best && row.Properties["hi"].(string) <= day(15) && row.Properties["value"] == a.Old && row.Properties["lo"].(string) <= day(a.Lo) && day(a.Hi) <= row.Properties["hi"].(string) {
			old = row
		}
	}
	apply = apply && old != nil
	node(g, "review", "Review", props{"vote": vote, "selected": best, "eligible": strings.Join(matches, " "), "permitted": apply, "received": day(15)}, 0)
	check(g.CreateEdge(ctx, edge("reviews", "review", "failure", "REVIEWS", props{})))
	if apply {
		// Publish the new version only after its complete, non-overlapping history is checked.
		for _, r := range spans(g, "v1") {
			if r.ID != old.ID {
				p := r.Properties
				check(g.CreateEdge(ctx, edge("copy-"+string(r.ID), "v2", string(r.EndNode), "STATE", props{"lo": p["lo"], "hi": p["hi"], "value": p["value"], "version": "v2"})))
				continue
			}
			for _, c := range cs {
				if c.id == best {
					if c.lo < a.Lo {
						state(g, "v2", "left", best, a.Old, c.lo, a.Lo)
					}
					state(g, "v2", "change", "incoming", a.Value, a.Lo, a.Hi)
					if a.Hi < c.hi {
						state(g, "v2", "right", best, a.Old, a.Hi, c.hi)
					}
				}
			}
		}
		from, to := spans(g, "v1"), spans(g, "v2")
		for d := 2; d < 31; d++ {
			expected := valueAt(from, d)
			if a.Lo <= d && d < a.Hi {
				expected = a.Value
			}
			assert(valueAt(to, d) == expected)
		}
		challenge(g, best, "CORRECTS")
		before := fact(g, "live")
		after := *before
		after.EndNode = "v2"
		check(g.UpdateEdge(ctx, storage.EdgeUpdateRequest{Before: before, After: &after}))
	}
	check(db.Close())
	db, g = open(path)
	defer func() { check(db.Close()) }()
	absent()
	active, x := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: "slot", Types: []string{"CURRENT"}})
	check(x)
	assert(len(active) == 1 && active[0].ID == "live" && active[0].EndNode == map[bool]storage.NodeID{true: "v2", false: "v1"}[apply])
	first, last := spans(g, "v1"), spans(g, string(active[0].EndNode))
	var changed []string
	for d := 2; d < 31; d++ {
		expected := "testing"
		if d >= 8 {
			expected = "ready"
		}
		assert(valueAt(first, d) == expected)
		if apply && a.Lo <= d && d < a.Hi {
			expected = a.Value
		}
		assert(valueAt(last, d) == expected)
		if valueAt(first, d) != valueAt(last, d) {
			changed = append(changed, fmt.Sprint(d))
		}
	}
	assert(len(first) == 3 && valueAt(last, 15) == "ready")
	if !apply {
		assert(len(spans(g, "v2")) == 0)
	}
	for _, c := range cs {
		n, x := g.GetNode(ctx, storage.NodeID(c.id))
		check(x)
		assert(n.Properties["content"] == c.text())
	}
	review, x := g.GetNode(ctx, "review")
	check(x)
	failure, x := g.GetNode(ctx, "failure")
	check(x)
	incoming, x := g.GetNode(ctx, "incoming")
	check(x)
	assert(review.Properties["vote"] == vote && review.Properties["permitted"] == apply && failure.Properties["error"] == err.Error() && incoming.Properties["content"] == a.Text && incoming.Properties["received"] == day(15))
	assert(fact(g, "reviews").EndNode == "failure" && fact(g, "failed").EndNode == "incoming")
	links, x := edgelink.Read(ctx, g, "claim-incoming", "CORRECTS", false)
	check(x)
	if apply {
		assert(len(links) == 1 && string(links[0].Target.ID) == "claim-"+best)
	} else {
		assert(len(links) == 0)
	}
	check(output.Encode(props{"id": a.ID, "error": string(violation.Type), "advice": vote, "applied": apply, "matches": len(matches), "best": best, "days": strings.Join(changed, " "), "version": active[0].EndNode}))
}
func main() {
	var cases []amendment
	read(&cases)
	for _, a := range cases {
		run(os.Args[1], a)
	}
}
