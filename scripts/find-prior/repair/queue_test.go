package main

// Stateful extension of the isolated single-amendment fixture in main.go.
// Only one worker can publish. Close and reopen between stages so the model
// request and the decision both have to come from the stored evidence.
import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"regexp"
	"sort"
	"strings"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

func property(g storage.Engine, id string) props {
	n, err := g.GetNode(ctx, storage.NodeID(id))
	check(err)
	return n.Properties
}

func current(g storage.Engine) string {
	rows, err := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: "slot", Types: []string{"CURRENT"}})
	check(err)
	assert(len(rows) == 1 && rows[0].ID == "live")
	return string(rows[0].EndNode)
}

func report(g storage.Engine, a amendment, d int) {
	data, err := json.Marshal(a)
	check(err)
	node(g, a.ID, "Report", props{"title": a.ID, "content": a.Text, "received": day(d), "payload": string(data)}, d)
	check(g.CreateEdge(ctx, edge("claim-"+a.ID, a.ID, "slot", "CLAIMS", props{"lo": day(a.Lo), "hi": day(a.Hi), "value": a.Value, "subject": a.Subject, "facet": a.Facet})))
}

func initialize(g storage.Engine) {
	e := cypher.NewStorageExecutor(g)
	query(e, "CREATE CONSTRAINT one_current FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1", nil)
	query(e, "CREATE CONSTRAINT valid FOR ()-[r:STATE]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.version", nil)
	node(g, "slot", "Slot", props{"subject": "Bike X", "facet": "status"}, 0)
	node(g, "base", "Timeline", props{"recorded": day(9)}, 0)
	for _, c := range []claim{{"early", "Bike X", "status", "testing", 2, 4}, {"past", "Bike X", "status", "testing", 4, 8}, {"ready", "Bike X", "status", "ready", 8, 31}} {
		report(g, amendment{ID: c.id, Subject: c.subject, Facet: c.facet, Text: c.text(), Value: c.value, Lo: c.lo, Hi: c.hi}, 9)
		state(g, "base", c.id, c.id, c.value, c.lo, c.hi)
	}
	check(g.CreateEdge(ctx, edge("live", "slot", "base", "CURRENT", props{})))
}

var conflictingReceipt = errors.New("report ID already bound to a different payload")

// Keep a restart cursor alongside the untrusted report. Redelivery never
// changes either the original receipt time or the version it challenged.
func remember(g storage.Engine, a amendment, d int) {
	assert(regexp.MustCompile("^[a-z]+$").MatchString(a.ID))
	key := "receipt-" + a.ID
	_, err := g.GetNode(ctx, storage.NodeID(key))
	if err == nil {
		if load(g, a.ID) != a {
			panic(conflictingReceipt)
		}
		return
	}
	if !errors.Is(err, storage.ErrNotFound) {
		check(err)
	}
	atomicWrite(g, func(view storage.Engine) {
		report(view, a, d)
		node(view, key, "Receipt", props{"version": current(view), "received": day(d)}, 0)
		check(view.CreateEdge(ctx, edge("received-"+a.ID, key, a.ID, "RECEIVED", props{})))
	})
}

func receive(g storage.Engine, a amendment, d int) {
	remember(g, a, d)
	route(g, a.ID, d)
}

func routed(g storage.Engine, id string) bool {
	_, err := g.GetEdge(ctx, storage.EdgeID("route-"+id))
	if errors.Is(err, storage.ErrNotFound) {
		return false
	}
	check(err)
	return true
}

func resumeIntake(g storage.Engine, d int) {
	rows, err := g.GetNodesByLabel(ctx, "Receipt")
	check(err)
	sort.Slice(rows, func(i, j int) bool {
		a, b := rows[i], rows[j]
		if a.Properties["received"] != b.Properties["received"] {
			return a.Properties["received"].(string) < b.Properties["received"].(string)
		}
		return a.ID < b.ID
	})
	for _, r := range rows {
		route(g, strings.TrimPrefix(string(r.ID), "receipt-"), d)
	}
}

// The cursor advances in the transaction that publishes its destination.
// An unexpected storage error leaves the receipt open for the next worker.
func route(g storage.Engine, id string, d int) {
	if routed(g, id) {
		return
	}
	key := "receipt-" + id
	receipt := property(g, key)
	received := receipt["received"].(string)
	v := receipt["version"].(string)
	assert(received <= day(d))
	a := load(g, id)
	finish := func(view storage.Engine, to string) {
		check(view.CreateEdge(ctx, edge("route-"+id, key, to, "ROUTED", props{"recorded": day(d)})))
	}
	if !a.Pointer && a.Lo < a.Hi && len(contextRows(g, v, a)) == 0 {
		atomicWrite(g, func(view storage.Engine) {
			live := current(view)
			slot := property(view, "slot")
			if live != v || !a.Authorized || a.Subject != slot["subject"] || a.Facet != slot["facet"] || a.Value == "" || a.Old != "" || a.Explicit || day(a.Hi) > received {
				node(view, "hold-"+id, "Hold", props{"reason": "unverified addition", "recorded": day(d)}, 0)
				check(view.CreateEdge(ctx, edge("holds-"+id, "hold-"+id, id, "HOLDS", props{})))
				finish(view, "hold-"+id)
				return
			}
			finish(view, publish(view, live, a, nil, d))
		})
		return
	}
	attempt := edge("attempt-"+a.ID, v, a.ID, "STATE", props{"version": v, "lo": day(a.Lo), "hi": day(a.Hi), "value": a.Value})
	want := storage.ConstraintTemporal
	if a.Pointer {
		attempt = edge("attempt-"+a.ID, "slot", a.ID, "CURRENT", props{})
		want = storage.ConstraintCardinality
	}
	err := g.CreateEdge(ctx, attempt)
	var violation *storage.ConstraintViolationError
	if err != nil && !errors.As(err, &violation) {
		check(err)
	}
	if violation == nil || violation.Type != want {
		panic(fmt.Sprintf("expected %s for %s, got %v", want, a.ID, err))
	}
	_, err = g.GetEdge(ctx, attempt.ID)
	assert(errors.Is(err, storage.ErrNotFound))
	atomicWrite(g, func(g storage.Engine) {
		key := "failure-" + a.ID
		node(g, key, "RejectedWrite", props{"reason": string(violation.Type), "detail": violation.Error(), "received": received, "recorded": day(d), "version": v}, 0)
		check(g.CreateEdge(ctx, edge("failed-"+a.ID, key, a.ID, "REJECTED", props{"validFrom": day(d), "validTo": day(31)})))
		finish(g, key)
	})
}

func load(g storage.Engine, id string) amendment {
	var a amendment
	check(json.Unmarshal([]byte(property(g, id)["payload"].(string)), &a))
	assert(a.ID == id)
	return a
}

// Check the surviving segment, not the wider interval in the original message.
func matching(g storage.Engine, v string, a amendment) []*storage.Edge {
	var found []*storage.Edge
	for _, r := range spans(g, v) {
		p := r.Properties
		if !a.Pointer && a.Lo < a.Hi && p["lo"].(string) <= day(a.Lo) && day(a.Hi) <= p["hi"].(string) && p["value"] == a.Old {
			found = append(found, r)
		}
	}
	return found
}
func connect(g storage.Engine, id, best, kind string, d int) {
	l := edgelink.Link{ID: storage.EdgeID(kind + "-" + id + "-" + best), Type: kind, From: storage.EdgeID("claim-" + id), To: storage.EdgeID("claim-" + best), Properties: props{"validFrom": day(d), "validTo": day(31)}}
	check(l.Create(ctx, g))
}

// Discover outstanding requests from the graph, even without the importer.
func pending(g storage.Engine) []string {
	return outstanding(g, "RejectedWrite", "failure-", "review-")
}

func awaitingDecision(g storage.Engine) []string {
	return outstanding(g, "Review", "review-", "decision-")
}

func outstanding(g storage.Engine, label, prefix, next string) []string {
	records, err := g.GetNodesByLabel(ctx, label)
	check(err)
	ids := []string{}
	for _, f := range records {
		id := strings.TrimPrefix(string(f.ID), prefix)
		_, err := g.GetNode(ctx, storage.NodeID(next+id))
		if errors.Is(err, storage.ErrNotFound) {
			ids = append(ids, id)
		} else {
			check(err)
		}
	}
	sort.Strings(ids)
	return ids
}

func contextRows(g storage.Engine, v string, a amendment) []*storage.Edge {
	var rows []*storage.Edge
	lo, hi := day(min(a.Lo, a.Hi)), day(max(a.Lo, a.Hi))
	for _, r := range spans(g, v) {
		p := r.Properties
		if p["lo"].(string) < hi && lo < p["hi"].(string) {
			rows = append(rows, r)
		}
	}
	sort.Slice(rows, func(i, j int) bool { return rows[i].Properties["lo"].(string) < rows[j].Properties["lo"].(string) })
	return rows
}

func review(g storage.Engine, id string, d int) {
	a := load(g, id)
	f := "failure-" + id
	fail := property(g, f)
	v := fail["version"].(string)
	targets := matching(g, v, a)
	scoped := os.Getenv("REVIEW_POLICY") == "segments"
	if scoped {
		targets = contextRows(g, v, a)
	}
	if len(targets) == 0 {
		targets = spans(g, v)
	}
	linked := map[string]bool{}
	for _, r := range targets {
		k := string(r.EndNode)
		if !linked[k] {
			linkID := storage.EdgeID("CHALLENGES-" + id + "-" + k)
			_, err := g.GetEdge(ctx, linkID)
			if errors.Is(err, storage.ErrNotFound) {
				connect(g, id, k, "CHALLENGES", d)
			} else {
				check(err)
			}
			linked[k] = true
		}
	}
	e := cypher.NewStorageExecutor(g)
	svc := search.NewService(g, 3, nil)
	defer func() { check(svc.Close()) }()
	e.SetSearchService(svc)
	check(svc.BuildIndexes(ctx))
	req := props{"query": a.Text, "types": []any{"Report"}, "embedding": []any{1.0, 0.0, 0.0}, "minRRFScore": 0.0, "limit": int64(2), "guided": props{"startId": f, "firstType": "REJECTED", "type": "CHALLENGES", "asOf": day(d), "joint": true, "fields": false}}
	pair := query(e, "CALL db.retrieve($req) YIELD node RETURN node.title AS id", props{"req": req})
	assert(len(pair) == 2 && pair[0][0] == id)
	best := pair[1][0].(string)
	paths, err := edgelink.Read(ctx, g, storage.EdgeID("claim-"+id), "CHALLENGES", false)
	check(err)
	ok := false
	for _, p := range paths {
		ok = ok || string(p.Target.ID) == "claim-"+best
	}
	assert(ok && linked[best])
	prior := property(g, best)["content"].(string)
	if scoped {
		var lines []string
		for _, r := range targets {
			p := r.Properties
			lines = append(lines, fmt.Sprintf("[%s, %s) %s", p["lo"], p["hi"], p["value"]))
		}
		prior = fmt.Sprintf("Recorded %s. Relevant state periods: %s. Selected original message: %s", day(d), strings.Join(lines, ", "), prior)
	}
	check(output.Encode(props{"review": id, "prior": prior, "incoming": a.Text, "error": fail["reason"]}))
	var vote string
	read(&vote)
	assert(vote == "CORRECT" || vote == "HOLD" || vote == "DUPLICATE")
	atomicWrite(g, func(g storage.Engine) {
		node(g, "review-"+id, "Review", props{"vote": vote, "evidence": prior, "policy": os.Getenv("REVIEW_POLICY"), "target": best, "recorded": day(d), "reviewer": os.Getenv("REVIEW_SOURCE")}, 0)
		check(g.CreateEdge(ctx, edge("reviews-"+id, "review-"+id, f, "REVIEWS", props{})))
	})
}

func permit(g storage.Engine, v string, a amendment, best string, d int) *storage.Edge {
	slot := property(g, "slot")
	rows := matching(g, v, a)
	if !a.Authorized || !a.Explicit || a.Subject != slot["subject"] || a.Facet != slot["facet"] || a.Value == a.Old || a.Value == "" || len(rows) != 1 || string(rows[0].EndNode) != best || rows[0].Properties["hi"].(string) > day(d) {
		return nil
	}
	return rows[0]
}

func publish(g storage.Engine, v string, a amendment, old *storage.Edge, d int) string {
	next := "revision-" + a.ID
	node(g, next, "Timeline", props{"recorded": day(d)}, 0)
	for i, r := range spans(g, v) {
		add := func(part, source string, value any, lo, hi string) {
			if lo < hi {
				check(g.CreateEdge(ctx, edge(fmt.Sprintf("%s-%d-%s", next, i, part), next, source, "STATE", props{"version": next, "value": value, "lo": lo, "hi": hi})))
			}
		}
		p := r.Properties
		lo, hi := p["lo"].(string), p["hi"].(string)
		if old == nil || r.ID != old.ID {
			add("copy", string(r.EndNode), p["value"], lo, hi)
			continue
		}
		add("left", string(r.EndNode), p["value"], lo, day(a.Lo))
		add("revision", a.ID, a.Value, day(a.Lo), day(a.Hi))
		add("right", string(r.EndNode), p["value"], day(a.Hi), hi)
	}
	if old == nil {
		// A trusted, non-overlapping addition still changes what we knew.
		slot := property(g, "slot")
		assert(a.Authorized && a.Subject == slot["subject"] && a.Facet == slot["facet"] && !a.Pointer && a.Value != "" && a.Lo < a.Hi)
		state(g, next, "gap", a.ID, a.Value, a.Lo, a.Hi)
	}
	before, after := spans(g, v), spans(g, next)
	for i := min(2, a.Lo); i < 31; i++ {
		want := a.Value
		if i < a.Lo || i >= a.Hi {
			want = valueAt(before, i)
		}
		assert(valueAt(after, i) == want)
	}
	check(g.CreateEdge(ctx, edge("based-"+a.ID, next, v, "BASED_ON", props{})))
	if old == nil {
		check(g.CreateEdge(ctx, edge("via-"+a.ID, next, a.ID, "BACKFILLED_BY", props{})))
	} else {
		check(g.CreateEdge(ctx, edge("via-"+a.ID, next, "decision-"+a.ID, "AUTHORIZED_BY", props{})))
		connect(g, a.ID, string(old.EndNode), "CORRECTS", d)
	}
	live := fact(g, "live")
	assert(string(live.EndNode) == v)
	updated := *live
	updated.EndNode = storage.NodeID(next)
	check(g.UpdateEdge(ctx, storage.EdgeUpdateRequest{Before: live, After: &updated}))
	return next
}

func decide(g storage.Engine, id string, d int) {
	if finished(g, id) {
		return
	}
	a := load(g, id)
	f, r := property(g, "failure-"+id), property(g, "review-"+id)
	base, best := f["version"].(string), r["target"].(string)
	v := current(g)
	snapshot := r["vote"] == "CORRECT" && permit(g, base, a, best, d) != nil
	old := permit(g, v, a, best, d)
	why := "ineligible"
	switch {
	case r["vote"] != "CORRECT":
		why = "declined"
	case base != v:
		why = "stale"
	case snapshot && old != nil:
		why = "approved"
	}
	node(g, "decision-"+id, "Decision", props{"reason": why, "recorded": day(d), "lo": day(a.Lo), "hi": day(a.Hi), "checked": v, "snapshot": snapshot}, 0)
	check(g.CreateEdge(ctx, edge("decides-"+id, "decision-"+id, "review-"+id, "DECIDES", props{})))
	if why == "approved" {
		publish(g, v, a, old, d)
	}
}

// A scheduled close is not a power failure. See atomic_test.go for rollback tests.
func stage(path string, work func(storage.Engine)) {
	db, g := open(path)
	defer func() { check(db.Close()) }()
	work(g)
}
func finished(g storage.Engine, id string) bool {
	_, err := g.GetNode(ctx, storage.NodeID("decision-"+id))
	if errors.Is(err, storage.ErrNotFound) {
		return false
	}
	check(err)
	return true
}

func audit(g storage.Engine, a amendment, d int) props {
	id := a.ID
	assert(a == load(g, id))
	f, r, b := property(g, "failure-"+id), property(g, "review-"+id), property(g, "decision-"+id)
	assert(f["detail"] != "" && f["received"] == day(d) && property(g, id)["received"] == day(d))
	assert(r["evidence"] != "" && r["policy"] == os.Getenv("REVIEW_POLICY") && r["recorded"] == day(d) && r["reviewer"] == os.Getenv("REVIEW_SOURCE"))
	assert(b["lo"] == day(a.Lo) && b["hi"] == day(a.Hi))
	assert(fact(g, "failed-"+id).EndNode == storage.NodeID(id) && fact(g, "reviews-"+id).EndNode == storage.NodeID("failure-"+id) && fact(g, "decides-"+id).EndNode == storage.NodeID("review-"+id))
	_, err := g.GetEdge(ctx, storage.EdgeID("attempt-"+id))
	assert(errors.Is(err, storage.ErrNotFound))
	links, err := edgelink.Read(ctx, g, storage.EdgeID("claim-"+id), "CORRECTS", false)
	check(err)
	v := b["checked"].(string)
	next := v
	applied := b["reason"] == "approved"
	if applied {
		next = "revision-" + id
		assert(len(links) == 1 && string(links[0].Target.ID) == "claim-"+r["target"].(string))
		assert(string(fact(g, "based-"+id).EndNode) == v && string(fact(g, "via-"+id).EndNode) == "decision-"+id)
		assert(property(g, next)["recorded"] == b["recorded"])
	} else {
		assert(len(links) == 0 && len(spans(g, "revision-"+id)) == 0)
	}
	before, after := spans(g, v), spans(g, next)
	changed := 0
	for i := 2; i < 31; i++ {
		want := valueAt(before, i)
		if applied && a.Lo <= i && i < a.Hi {
			want = a.Value
			changed++
		}
		assert(valueAt(after, i) == want)
	}
	return props{"id": id, "error": f["reason"], "advice": r["vote"], "prior": r["target"], "base": f["version"], "checked": v, "snapshot": b["snapshot"], "decision": b["reason"], "changed": changed, "received": f["received"], "decided": b["recorded"], "version": next}
}

// Walk only published versions from CURRENT. Prepared rows cannot participate.
func knownAt(g storage.Engine, recorded int) string {
	v := current(g)
	seen := map[string]bool{}
	for property(g, v)["recorded"].(string) > day(recorded) {
		assert(!seen[v])
		seen[v] = true
		from := v
		rows, err := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: storage.NodeID(v), Types: []string{"BASED_ON"}})
		check(err)
		v = ""
		for _, r := range rows {
			if string(r.StartNode) == from {
				assert(v == "")
				v = string(r.EndNode)
			}
		}
		if v == "" {
			return ""
		}
	}
	return v
}

func TestReviewQueue(t *testing.T) {
	path := os.Getenv("QUEUE_ROOT")
	if path == "" {
		t.Skip("run via queue.sh with a fresh store and review stream")
	}
	var stream []amendment
	read(&stream)
	assert(len(stream) >= 2)
	stage(path, initialize)
	finish := func(id string, d int) {
		stage(path, func(g storage.Engine) { resolve(g, id, d) })
		stage(path, func(g storage.Engine) { resolve(g, id, d) })
	}
	for i, a := range stream {
		d := 10 + i
		// Simulate losing the intake worker after receipt, before any check.
		stage(path, func(g storage.Engine) { remember(g, a, d) })
		stage(path, func(g storage.Engine) { resumeIntake(g, d); receive(g, a, d); assert(routed(g, a.ID)) })
		stage(path, func(g storage.Engine) {
			ids := pending(g)
			assert(len(ids) == 1 && ids[0] == a.ID)
			// Worker goes away before it can obtain advice.
			if i == 0 {
				links := matching(g, current(g), load(g, ids[0]))
				assert(len(links) == 1)
				connect(g, ids[0], string(links[0].EndNode), "CHALLENGES", d)
			}
		})
		stage(path, func(g storage.Engine) {
			ids := pending(g)
			assert(len(ids) == 1 && ids[0] == a.ID && !finished(g, a.ID))
			review(g, ids[0], d)
			assert(len(pending(g)) == 0)
		})
		if i == 0 {
			continue
		}
		finish(a.ID, d)
		if i == 1 {
			finish(stream[0].ID, d)
		}
	}
	stage(path, func(g storage.Engine) {
		assert(len(awaitingDecision(g)) == 0)
		original, last := spans(g, "base"), spans(g, current(g))
		for i := 2; i < 31; i++ {
			want := "testing"
			if i >= 8 {
				want = "ready"
				assert(valueAt(last, i) == want)
			}
			assert(valueAt(original, i) == want)
		}
		assert(knownAt(g, 8) == "" && knownAt(g, 9) == "base" && knownAt(g, 10) == "base")
		results := make([]props, len(stream))
		for i, a := range stream {
			results[i] = audit(g, a, 10+i)
		}
		// Decisions complete in order 1, 0, 2, ... . An independent account
		// reconstructed from those decisions must agree at every cutoff.
		v := "base"
		for d := 11; d < 10+len(stream); d++ {
			for _, r := range results {
				if r["decided"] == day(d) && r["decision"] == "approved" {
					assert(r["checked"] == v)
					v = r["version"].(string)
				}
			}
			assert(knownAt(g, d) == v)
		}
		assert(v == current(g))
		for _, r := range results {
			check(output.Encode(r))
		}
	})
}

func TestLateGap(t *testing.T) {
	path := t.TempDir()
	stage(path, initialize)
	stage(path, func(g storage.Engine) {
		a := amendment{ID: "late", Authorized: true, Subject: "Bike X", Facet: "status", Value: "new", Lo: 1, Hi: 2, Text: "Reported Jan 15. New from Jan 1 up to Jan 2."}
		receive(g, a, 15)
	})
	stage(path, func(g storage.Engine) {
		for _, r := range spans(g, knownAt(g, 14)) {
			if r.Properties["lo"].(string) <= day(1) {
				t.Fatal("Jan 1 report visible before its Jan 15 receipt")
			}
		}
		assert(knownAt(g, 14) == "base" && knownAt(g, 15) == current(g) && current(g) != "base")
		assert(fact(g, "via-late").Type == "BACKFILLED_BY" && fact(g, "via-late").EndNode == "late")
		assert(property(g, "late")["received"] == day(15) && len(spans(g, "base")) == 3)
		rows := spans(g, current(g))
		assert(valueAt(rows, 1) == "new" && valueAt(rows, 2) == "testing" && valueAt(rows, 15) == "ready" && len(pending(g)) == 0)
	})
}

func TestSurvivingSegment(t *testing.T) {
	path := t.TempDir()
	stage(path, initialize)
	stage(path, func(g storage.Engine) {
		a := amendment{Subject: "Bike X", Facet: "status", Explicit: true, Authorized: true, Old: "testing", Value: "paused", Lo: 5, Hi: 7}
		assert(permit(g, "base", a, "past", 10) != nil)
		for _, change := range []func(*amendment){
			func(x *amendment) { x.Facet = "owner" }, func(x *amendment) { x.Subject = "Bike Y" },
			func(x *amendment) { x.Value = "" }, func(x *amendment) { x.Hi = 9 }, func(x *amendment) { x.Lo = 3 },
			func(x *amendment) { x.Explicit = false }, func(x *amendment) { x.Authorized = false },
			func(x *amendment) { x.Lo = x.Hi }, func(x *amendment) { x.Pointer = true },
		} {
			b := a
			change(&b)
			assert(permit(g, "base", b, "past", 10) == nil)
		}
		assert(permit(g, "base", a, "early", 10) == nil)
	})
}
