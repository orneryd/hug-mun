package main

import (
	"context"
	"errors"
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

// Simulate worker failure before the chosen mutation reaches storage.
type interruption struct {
	storage.Engine
	stop string
}

var stopped = errors.New("interrupted")

func (w interruption) CreateEdge(c context.Context, e *storage.Edge) error {
	if e.Type == w.stop {
		return stopped
	}
	return w.Engine.CreateEdge(c, e)
}
func (w interruption) UpdateEdge(c context.Context, u storage.EdgeUpdateRequest) error {
	if w.stop == "CURRENT" {
		return stopped
	}
	return w.Engine.UpdateEdge(c, u)
}

func interrupt(t *testing.T, work func()) {
	t.Helper()
	defer func() {
		if err := recover(); err != stopped {
			if err != nil {
				panic(err)
			}
			t.Fatalf("expected injected stop, got %v", err)
		}
	}()
	work()
}

func seedVote(g storage.Engine, id string) {
	receive(g, correction(id), 10)
	forceVote(g, id, 10)
}
func forceVote(g storage.Engine, id string, d int) {
	// Fixed approval isolates publication from inference.
	node(g, "review-"+id, "Review", props{"target": "past", "vote": "CORRECT", "recorded": day(d), "evidence": "testing", "reviewer": "forced", "policy": "fixture"}, 0)
	check(g.CreateEdge(ctx, edge("reviews-"+id, "review-"+id, "failure-"+id, "REVIEWS", props{})))
}

func TestInterruptedDecision(t *testing.T) {
	for _, stop := range []string{"CURRENT", "DECIDES", "STATE", "BASED_ON", "AUTHORIZED_BY", "CORRECTS"} {
		t.Run(stop, func(t *testing.T) {
			path := t.TempDir()
			stage(path, func(g storage.Engine) { initialize(g); seedVote(g, "late") })
			stage(path, func(g storage.Engine) {
				interrupt(t, func() { atomicWrite(g, func(view storage.Engine) { decide(interruption{view, stop}, "late", 11) }) })
			})
			stage(path, func(g storage.Engine) {
				if finished(g, "late") || current(g) != "base" || len(spans(g, "revision-late")) != 0 {
					t.Fatalf("partial decision after stop before %s, current=%s, decision=%v", stop, current(g), finished(g, "late"))
				}
				for _, id := range []storage.EdgeID{"decides-late", "based-late", "via-late", "CORRECTS-late-past"} {
					_, err := g.GetEdge(ctx, id)
					assert(errors.Is(err, storage.ErrNotFound))
				}
				_, err := g.GetNode(ctx, "revision-late")
				assert(errors.Is(err, storage.ErrNotFound))
				assert(property(g, "review-late")["vote"] == "CORRECT")
				ids := awaitingDecision(g)
				assert(len(ids) == 1 && ids[0] == "late")
				resolve(g, ids[0], 12)
			})
			stage(path, func(g storage.Engine) {
				assert(len(awaitingDecision(g)) == 0)
				resolve(g, "late", 13)
				assert(current(g) == "revision-late" && knownAt(g, 11) == "base" && knownAt(g, 12) == current(g))
				assert(property(g, "decision-late")["recorded"] == day(12))
				assert(fact(g, "CORRECTS-late-past").Properties["targetEdgeId"] == "claim-past")
				assert(len(spans(g, current(g))) == 5 && valueAt(spans(g, current(g)), 5) == "paused")
			})
		})
	}
}

func TestInterruptedLateAddition(t *testing.T) {
	path := t.TempDir()
	a := amendment{ID: "late", Authorized: true, Subject: "Bike X", Facet: "status", Value: "new", Lo: 1, Hi: 2, Text: "New on Jan 1."}
	stage(path, func(g storage.Engine) { initialize(g); remember(g, a, 15) })
	stage(path, func(g storage.Engine) {
		interrupt(t, func() {
			atomicWrite(g, func(v storage.Engine) { publish(interruption{v, "CURRENT"}, current(v), a, nil, 15) })
		})
	})
	stage(path, func(g storage.Engine) {
		assert(current(g) == "base" && len(spans(g, "revision-late")) == 0)
		assert(property(g, "late")["received"] == day(15))
		resumeIntake(g, 16)
		receive(g, a, 17)
		assert(fact(g, "route-late").EndNode == "revision-late" && fact(g, "route-late").Properties["recorded"] == day(16))
	})
	stage(path, func(g storage.Engine) {
		assert(knownAt(g, 15) == "base" && knownAt(g, 16) == "revision-late")
		assert(fact(g, "via-late").Type == "BACKFILLED_BY" && valueAt(spans(g, current(g)), 1) == "new")
	})
}

func TestInterruptedStale(t *testing.T) {
	path := t.TempDir()
	stage(path, func(g storage.Engine) { initialize(g); seedVote(g, "late"); seedVote(g, "other") })
	stage(path, func(g storage.Engine) {
		interrupt(t, func() { atomicWrite(g, func(v storage.Engine) { decide(interruption{v, "CURRENT"}, "late", 11) }) })
		resolve(g, "other", 12)
	})
	stage(path, func(g storage.Engine) {
		resolve(g, "late", 13)
		assert(current(g) == "revision-other" && property(g, "decision-late")["reason"] == "stale")
		assert(len(spans(g, "revision-late")) == 0)
	})
}

// Check actual constraints via the same adapter used to publish. A violation
// may be surfaced by the operation or by the final commit.
func TestTransactionalAdmission(t *testing.T) {
	for _, kind := range []string{"STATE", "CURRENT"} {
		t.Run(kind, func(t *testing.T) {
			path := t.TempDir()
			stage(path, initialize)
			stage(path, func(g storage.Engine) {
				want := storage.ConstraintTemporal
				invalid := edge("bad", "base", "ready", "STATE", props{"version": "base", "lo": day(3), "hi": day(6), "value": "ready"})
				if kind == "CURRENT" {
					want = storage.ConstraintCardinality
					invalid = edge("bad", "slot", "past", "CURRENT", props{})
				}
				defer func() {
					var violation *storage.ConstraintViolationError
					failure := recover()
					err, ok := failure.(error)
					if !ok || !errors.As(err, &violation) || violation.Type != want {
						t.Fatalf("expected %v, got %v", want, failure)
					}
				}()
				atomicWrite(g, func(v storage.Engine) {
					node(v, "unpublished", "Decision", props{"reason": "sentinel"}, 0)
					check(v.CreateEdge(ctx, invalid))
				})
			})
			stage(path, func(g storage.Engine) {
				_, err := g.GetNode(ctx, "unpublished")
				assert(errors.Is(err, storage.ErrNotFound))
				_, err = g.GetEdge(ctx, "bad")
				assert(errors.Is(err, storage.ErrNotFound))
				assert(current(g) == "base" && len(spans(g, "base")) == 3)
			})
		})
	}
}

func TestUntrustedGap(t *testing.T) {
	path := t.TempDir()
	stage(path, initialize)
	stage(path, func(g storage.Engine) {
		a := amendment{ID: "unnamed", Subject: "Bike X", Facet: "status", Value: "new", Lo: 1, Hi: 2, Text: "New on Jan 1."}
		receive(g, a, 15)
		a.ID = "orphan"
		a.Authorized = true
		a.Explicit = true
		a.Old = "lost"
		receive(g, a, 15)
	})
	stage(path, func(g storage.Engine) {
		assert(current(g) == "base" && len(spans(g, "base")) == 3 && len(pending(g)) == 0)
		for _, id := range []string{"unnamed", "orphan"} {
			assert(property(g, "hold-"+id)["recorded"] == day(15))
			assert(string(fact(g, "route-"+id).EndNode) == "hold-"+id)
			assert(string(fact(g, "holds-"+id).EndNode) == id && len(spans(g, "revision-"+id)) == 0)
		}
	})
}

func TestLostIntake(t *testing.T) {
	path := t.TempDir()
	a := correction("late")
	stage(path, func(g storage.Engine) {
		initialize(g)
		remember(g, a, 10)
	})
	stage(path, func(g storage.Engine) {
		assert(!routed(g, a.ID) && len(pending(g)) == 0)
		interrupt(t, func() { route(interruption{g, "STATE"}, a.ID, 11) })
		assert(!routed(g, a.ID) && len(pending(g)) == 0)
	})
	stage(path, func(g storage.Engine) {
		receive(g, a, 12)
		assert(property(g, "failure-late")["recorded"] == day(12))
		assert(property(g, "failure-late")["reason"] == string(storage.ConstraintTemporal))
		assert(current(g) == "base")
	})
	stage(path, func(g storage.Engine) {
		resumeIntake(g, 13)
		receive(g, a, 13)
		assert(fact(g, "route-late").EndNode == "failure-late" && fact(g, "route-late").Properties["recorded"] == day(12))
		changed := a
		changed.Value = "invented"
		func() {
			defer func() {
				if e := recover(); e != conflictingReceipt {
					t.Fatalf("mismatched redelivery returned %v", e)
				}
			}()
			receive(g, changed, 13)
		}()
		assert(load(g, a.ID) == a)
	})
	stage(path, func(g storage.Engine) {
		if len(pending(g)) != 1 || property(g, "late")["received"] != day(10) || property(g, "failure-late")["received"] != day(10) {
			t.Fatal("lost review or receipt timestamp")
		}
	})
}

func correction(id string) amendment {
	return amendment{ID: id, Subject: "Bike X", Facet: "status", Old: "testing", Value: "paused", Lo: 5, Hi: 7, Authorized: true, Explicit: true, Text: "Correct testing to paused for Jan 5 and 6."}
}

func TestStaleReceipt(t *testing.T) {
	path := t.TempDir()
	stage(path, func(g storage.Engine) {
		initialize(g)
		remember(g, correction("late"), 10)
		remember(g, amendment{ID: "gap", Authorized: true, Subject: "Bike X", Facet: "status", Lo: 1, Hi: 2, Value: "new", Text: "New on Jan 1."}, 10)
		seedVote(g, "other")
		resolve(g, "other", 11)
	})
	stage(path, func(g storage.Engine) {
		resumeIntake(g, 12)
		assert(property(g, "failure-late")["version"] == "base")
		assert(fact(g, "route-gap").EndNode == "hold-gap")
		forceVote(g, "late", 12)
		resolve(g, "late", 12)
	})
	stage(path, func(g storage.Engine) {
		assert(property(g, "decision-late")["reason"] == "stale" && current(g) == "revision-other")
		assert(len(spans(g, "revision-late")) == 0 && len(spans(g, "revision-gap")) == 0)
	})
}
