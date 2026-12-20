// Offline single-writer stress fixture. JSON lines on stdin/stdout form the
// interface to an advisory reviewer. The model cannot issue database writes.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"os"
	"reflect"
	"regexp"
	"strings"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any
type proposal struct {
	ID, Kind, Old, Value, Start, End, Ref, Text string
	Possible                                    string
	Cut                                         int
	Authorized                                  bool
}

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
func guided(g storage.Engine, exec *cypher.StorageExecutor, when string) [][]any {
	svc := search.NewService(g, 3, nil)
	defer func() { check(svc.Close()) }()
	exec.SetSearchService(svc)
	check(svc.BuildIndexes(ctx))
	req := props{"query": "status report", "types": []any{"Report"}, "limit": int64(2), "minRRFScore": 0.0,
		"embedding": []any{1.0, 0.0, 0.0},
		"guided":    props{"type": "CHALLENGES", "joint": true, "asOf": when, "fields": false}}
	return query(exec, "CALL db.retrieve($req) YIELD node RETURN node.title AS title, node.content AS content", props{"req": req})
}
func allow(p proposal, advice string, old props) bool {
	return advice == "CORRECT" && p.Authorized && p.Ref == old["source"] &&
		p.Kind == "STATE" && p.Start == old["lo"] && p.End == old["hi"] && p.Value != old["value"]
}

func run(root string, p proposal) {
	assert(regexp.MustCompile("^[a-zA-Z0-9_-]+$").MatchString(p.ID))
	path := root + "/" + p.ID
	db, g := open(path)
	exec := cypher.NewStorageExecutor(g)
	query(exec, "CREATE CONSTRAINT one_current FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1", nil)
	query(exec, "CREATE CONSTRAINT sane FOR ()-[r:STATE]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.subject", nil)
	for _, id := range []string{"subject", "past", "now", "incoming"} {
		node(g, id, "Slot", props{}, 0)
	}
	old := props{"subject": "item", "lo": "2026-01-04", "hi": "2026-01-08", "value": p.Old, "source": "R1"}
	now := props{"subject": "item", "lo": "2026-01-08", "hi": "2026-02-01", "value": "ready", "source": "R2"}
	receipt := "2026-01-15"
	witness := p.Cut > 0
	if witness {
		at := time.Date(2026, 1, 1, 0, p.Cut, 0, 0, time.UTC)
		receipt = at.Format(time.RFC3339)
		node(g, "options", "Candidates", props{"choices": p.Possible, "recorded": receipt}, 0)
		ids := strings.Fields(p.Possible)
		if len(ids) != 1 {
			check(db.Close())
			db, g = open(path)
			defer func() { check(db.Close()) }()
			choices, e := g.GetNode(ctx, "options")
			check(e)
			assert(choices.Properties["choices"] == p.Possible)
			for _, k := range []string{"CURRENT", "STATE"} {
				edges, e := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: "subject", Types: []string{k}})
				check(e)
				assert(len(edges) == 0)
			}
			check(output.Encode(props{"id": p.ID, "outcome": "ambiguous", "current": "", "advice": "", "error": "", "states": 0, "past": ""}))
			return
		}
		assert(p.Kind == "CURRENT")
		p.Start, p.End = receipt, at.Add(time.Minute).Format(time.RFC3339)
		now = props{"subject": p.ID, "lo": p.Start, "hi": p.End, "value": ids[0], "source": "R2"}
	} else {
		check(g.CreateEdge(ctx, edge("past", "subject", "past", "STATE", old)))
	}
	check(g.CreateEdge(ctx, edge("now", "subject", "now", "STATE", now)))
	check(g.CreateEdge(ctx, edge("live", "subject", "now", "CURRENT", props{})))
	target := "past"
	if p.Kind == "CURRENT" {
		target = "live"
	}
	before := fact(g, target)
	prior := fmt.Sprintf("Status report R1. From Jan 4 up to Jan 8 the recorded value was %s.", p.Old)
	if target == "live" {
		prior = fmt.Sprintf("Status report R2. The only current state is %s.", now["value"])
	}
	originalReceipt := "2026-01-08"
	if witness {
		originalReceipt = receipt
	}
	for i, text := range []string{"Status report. Unrelated inventory.", prior, "Status report. " + p.Text} {
		id := []string{"noise", "original", "proposal"}[i]
		propsN := props{"title": id, "content": text, "received": []string{"2025-12-30", originalReceipt, receipt}[i]}
		node(g, id, "Report", propsN, i)
		if i != 0 {
			dest := map[string]string{"original": string(before.EndNode), "proposal": "incoming"}[id]
			check(g.CreateEdge(ctx, edge(id+"-claim", id, dest, "CLAIMS", props{})))
		}
	}
	candidate := props{"subject": now["subject"], "lo": p.Start, "hi": p.End, "value": p.Value, "source": "proposal"}
	err := g.CreateEdge(ctx, edge("attempt", "subject", "incoming", p.Kind, candidate))
	result := props{"id": p.ID, "outcome": "added", "advice": "", "error": ""}
	if err != nil {
		var violation *storage.ConstraintViolationError
		if !errors.As(err, &violation) {
			panic(err)
		}
		assert(violation.Type == storage.ConstraintTemporal || violation.Type == storage.ConstraintCardinality)
		_, e := g.GetEdge(ctx, "attempt")
		assert(errors.Is(e, storage.ErrNotFound))
		assert(reflect.DeepEqual(fact(g, target).Properties, before.Properties))
		result["error"] = string(violation.Type)
		node(g, "rejected", "RejectedWrite", props{"recorded": receipt, "error": err.Error(), "validFrom": p.Start, "validTo": p.End, "ref": p.Ref, "authorized": p.Authorized, "value": p.Value, "prior": string(before.ID)}, 0)
		check(g.CreateEdge(ctx, edge("rejected-claim", "rejected", "proposal", "REJECTED", props{})))
		// The challenge is an observation about a failed write, never an accepted state.
		link := edgelink.Link{ID: "challenge", From: "proposal-claim", To: "original-claim", Type: "CHALLENGES",
			Properties: props{"validFrom": receipt, "validTo": "2026-02-01", "reason": string(violation.Type)}}
		check(link.Create(ctx, g))
		pair := guided(g, exec, receipt)
		if len(pair) != 2 || pair[0][0] != "proposal" || pair[1][0] != "original" {
			panic(fmt.Sprint("pair ", pair))
		}
		paths, e := edgelink.Read(ctx, g, "proposal-claim", "CHALLENGES", false)
		check(e)
		assert(len(paths) == 1 && paths[0].Target.ID == "original-claim")
		check(output.Encode(props{"review": p.ID, "error": result["error"], "incoming": pair[0][1], "prior": pair[1][1]}))
		var advice string
		read(&advice)
		outcome := "held"
		if allow(p, advice, before.Properties) {
			outcome = "corrected"
		}
		if p.Kind == "STATE" && p.Start == old["lo"] && p.End == old["hi"] && p.Value == old["value"] {
			outcome = "duplicate"
		}
		result["outcome"], result["advice"] = outcome, advice
		node(g, "review", "Review", props{"recorded": receipt, "modelVote": advice, "proposed": outcome}, 0)
		check(g.CreateEdge(ctx, edge("reviews", "review", "rejected", "REVIEWS", props{})))
		if outcome == "corrected" {
			after := *before
			after.Properties = maps.Clone(before.Properties)
			after.Properties["value"], after.Properties["source"] = p.Value, "proposal"
			check(g.UpdateEdge(ctx, storage.EdgeUpdateRequest{Before: before, After: &after}))
			link.ID, link.Type = "amendment", "CORRECTS"
			check(link.Create(ctx, g))
		}
	}
	check(db.Close())
	db, g = open(path)
	defer func() { check(db.Close()) }()
	current, e := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: "subject", Types: []string{"CURRENT"}})
	check(e)
	assert(len(current) == 1 && current[0].ID == "live" && current[0].EndNode == "now")
	assert(fact(g, "now").Properties["value"] == now["value"])
	states, e := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: "subject", Types: []string{"STATE"}})
	check(e)
	want := 2
	if witness {
		want = 1
	}
	if err == nil {
		want++
		assert(fact(g, "attempt").Properties["value"] == p.Value)
	} else {
		review, e := g.GetNode(ctx, "review")
		check(e)
		assert(review.Properties["proposed"] == result["outcome"] && review.Properties["modelVote"] == result["advice"])
		rejected, e := g.GetNode(ctx, "rejected")
		check(e)
		assert(rejected.Properties["error"] == err.Error() && rejected.Properties["validFrom"] == p.Start && rejected.Properties["recorded"] == receipt)
		assert(fact(g, "reviews").EndNode == "rejected" && fact(g, "rejected-claim").EndNode == "proposal")
		_, e = g.GetEdge(ctx, "attempt")
		assert(errors.Is(e, storage.ErrNotFound))
	}
	assert(len(states) == want)
	expected := p.Old
	corrected, e := edgelink.Read(ctx, g, "original-claim", "CORRECTS", true)
	check(e)
	if result["outcome"] == "corrected" {
		expected = p.Value
		assert(len(corrected) == 1 && corrected[0].Source.ID == "proposal-claim")
	} else {
		assert(len(corrected) == 0)
	}
	if !witness {
		assert(fact(g, "past").Properties["value"] == expected)
	}
	orig, e := g.GetNode(ctx, "original")
	check(e)
	assert(orig.Properties["content"] == prior)
	result["states"], result["past"], result["current"] = len(states), expected, now["value"]
	check(output.Encode(result))
}

func main() {
	var cases []proposal
	read(&cases)
	for _, p := range cases {
		run(os.Args[1], p)
	}
}
