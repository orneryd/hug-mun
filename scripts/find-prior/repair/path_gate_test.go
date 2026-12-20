package main

import (
	"errors"
	"fmt"
	"os"
	"testing"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/storage"
)

// One authorized writer. Times are integer minute offsets from a fixed origin.
// Equality patterns collapse assignments that agree on every sighting pair.
type pathReport struct {
	Text             string
	Lo, Hi, Received int
}
type pathSnapshot struct {
	Version, Prior, Correction string
	Recorded                   int
	Reports                    map[string]pathReport
	Patterns                   [][][2]string
	Triples                    [][3]string
}
type pathResult struct {
	ID, Status string
	Sources    [3]string
	Witnesses  int
}

var noHistory = errors.New("NO_COMMON_HISTORY")

func admission(n, total int) (string, error) {
	if total < 1 || n < 0 || n > total {
		return "", errors.New("invalid universe")
	}
	if n == 0 {
		return "rejected", noHistory
	}
	if n < total {
		return "provisional", nil
	}
	return "certain", nil
}

func TestAdmission(t *testing.T) {
	for _, r := range []struct {
		n, m int
		want string
		bad  bool
	}{{0, 0, "", true}, {1, 0, "", true}, {-1, 1, "", true}, {0, 2, "rejected", true}, {1, 2, "provisional", false}, {2, 2, "certain", false}} {
		st, err := admission(r.n, r.m)
		if st != r.want || (err != nil) != r.bad || errors.Is(err, noHistory) != (st == "rejected") {
			t.Fatal(r, st, err)
		}
	}
}

func storeSnapshot(g storage.Engine, s pathSnapshot) {
	assert(s.Version != "" && len(s.Patterns) > 0 && len(s.Triples) > 0)
	node(g, s.Version, "Snapshot", props{"recorded": s.Recorded, "worlds": len(s.Patterns)}, 0)
	if s.Prior != "" {
		assert(s.Correction != "" && property(g, s.Prior)["recorded"].(int64) < int64(s.Recorded))
		check(g.CreateEdge(ctx, edge("sup-"+s.Version, s.Version, s.Prior, "SUPERSEDES", props{"reason": s.Correction, "recorded": s.Recorded})))
	}
	for k, r := range s.Reports {
		assert(r.Text != "" && r.Lo <= r.Hi && r.Received <= s.Recorded)
		id := s.Version + "-" + k
		node(g, id, "Observation", props{"rid": id, "content": r.Text, "received": r.Received, "lo": r.Lo, "hi": r.Hi}, 0)
		check(g.CreateEdge(ctx, edge("obs-"+id, id, s.Version, "ASSERTS", props{})))
	}
	for i, pattern := range s.Patterns {
		for _, p := range pattern {
			assert(p[0] < p[1] && s.Reports[p[0]].Text != "" && s.Reports[p[1]].Text != "")
			for _, d := range [][2]string{p, {p[1], p[0]}} {
				a, b := s.Version+"-"+d[0], s.Version+"-"+d[1]
				check(g.CreateEdge(ctx, edge(fmt.Sprintf("%s-%s-%d", a, b, i), a, b, "POSSIBLE", props{"history": i})))
			}
		}
	}
}

func evaluatePath(g storage.Engine, s pathSnapshot, triple [3]string) pathResult {
	v := s.Version + "-"
	a, b, c := v+triple[0], v+triple[1], v+triple[2]
	assert(a < c && a != b && b != c)
	p := props{"a": a, "b": b, "c": c}
	rows := query(cypher.NewStorageExecutor(g), `MATCH (a:Observation)-[x:POSSIBLE]->(b:Observation)-[y:POSSIBLE]->(c:Observation)
 WHERE a.rid = $a AND b.rid = $b AND c.rid = $c
 RETURN DISTINCT x.history,y.history`, p)
	assert(len(rows) > 0)
	joint := map[any]bool{}
	for _, r := range rows {
		assert(len(r) == 2 && r[0] != nil && r[1] != nil)
		if r[0] == r[1] {
			joint[r[0]] = true
		}
	}
	total := property(g, s.Version)["worlds"].(int64)
	st, err := admission(len(joint), int(total))
	if err != nil && !errors.Is(err, noHistory) {
		panic(err)
	}
	id := a + "-" + triple[1] + "-" + triple[2]
	return pathResult{id, st, triple, len(joint)}
}

// Source offsets count minutes after the fictional map origin.
// NornicDB interprets integral epoch bounds as Unix seconds.
func pathEpoch(minute int) int64 {
	return time.Date(2026, 1, 15, 21, 0, 0, 0, time.FixedZone("MST", -7*3600)).Unix() + int64(minute)*60
}

func TestPathEpoch(t *testing.T) {
	if got := time.Unix(pathEpoch(10), 0).UTC().Format(time.RFC3339); got != "2026-01-16T04:10:00Z" {
		t.Fatal(got)
	}
	if pathEpoch(11)-pathEpoch(10) != 60 {
		t.Fatal("minute lost")
	}
}

func recordPath(g storage.Engine, s pathSnapshot, r pathResult) {
	id := r.ID
	node(g, id, "Proposal", props{"status": r.Status, "recorded": s.Recorded, "witnesses": r.Witnesses}, 0)
	check(g.CreateEdge(ctx, edge("trial-"+id, id, s.Version, "PROPOSES", props{})))
	for i, k := range r.Sources {
		link := edgelink.Link{ID: storage.EdgeID(fmt.Sprintf("support-%s-%d", id, i)), Type: "USES", From: storage.EdgeID("trial-" + id), To: storage.EdgeID("obs-" + s.Version + "-" + k)}
		check(link.Create(ctx, g))
	}
	if r.Status == "rejected" {
		node(g, "fail-"+id, "Rejection", props{"reason": noHistory.Error(), "recorded": s.Recorded}, 0)
		check(g.CreateEdge(ctx, edge("stop-"+id, "fail-"+id, id, "REJECTS", props{})))
	}
	if r.Status == "certain" {
		// This fixture only publishes an exact time if all source windows intersect in one minute.
		lo, hi := s.Reports[r.Sources[0]].Lo, s.Reports[r.Sources[0]].Hi
		for _, k := range r.Sources[1:] {
			lo = max(lo, s.Reports[k].Lo)
			hi = min(hi, s.Reports[k].Hi)
		}
		assert(lo == hi)
		interval := props{"lo": pathEpoch(lo), "hi": pathEpoch(hi + 1), "recorded": s.Recorded, "version": id}
		check(g.CreateEdge(ctx, edge("admit-"+id, id, s.Version, "SAME_SIGHTING", interval)))
		check(g.CreateEdge(ctx, edge("current-"+id, id, s.Version, "ACCEPTED", props{})))
		if s.Prior != "" {
			prev := s.Prior + "-" + r.Sources[0] + "-" + r.Sources[1] + "-" + r.Sources[2]
			assert(property(g, prev)["status"] == "rejected")
			assert(fact(g, "reviewed-"+prev).EndNode == storage.NodeID("fail-"+prev))
			check(g.CreateEdge(ctx, edge("revision-"+id, id, prev, "RECONSIDERS", props{"recorded": s.Recorded})))
		}
	}
}

func TestPathGate(t *testing.T) {
	path := os.Getenv("ADMISSION_DB")
	if path == "" {
		t.Skip("requires private study stream")
	}
	var snapshots []pathSnapshot
	read(&snapshots)
	assert(len(snapshots) > 0)
	stage(path, func(g storage.Engine) {
		e := cypher.NewStorageExecutor(g)
		query(e, "CREATE CONSTRAINT one_path FOR ()-[r:ACCEPTED]->() REQUIRE MAX COUNT 1", nil)
		query(e, "CREATE CONSTRAINT unique_time FOR ()-[r:SAME_SIGHTING]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.version", nil)
	})
	for _, s := range snapshots {
		stage(path, func(g storage.Engine) { atomicWrite(g, func(tx storage.Engine) { storeSnapshot(tx, s) }) })
		var results []pathResult
		stage(path, func(g storage.Engine) {
			for _, triple := range s.Triples {
				r := evaluatePath(g, s, triple)
				atomicWrite(g, func(tx storage.Engine) { recordPath(tx, s, r) })
				results = append(results, r)
			}
		})
		stage(path, func(g storage.Engine) {
			for _, r := range results {
				paths, err := edgelink.Read(ctx, g, storage.EdgeID("trial-"+r.ID), "USES", false)
				check(err)
				assert(len(paths) == 3)
				if r.Status != "rejected" {
					continue
				}
				var evidence []string
				for _, k := range r.Sources {
					source := s.Version + "-" + k
					found := false
					for _, p := range paths {
						if p.Target.ID == storage.EdgeID("obs-"+source) {
							found = true
						}
					}
					assert(found)
					evidence = append(evidence, property(g, source)["content"].(string))
				}
				check(output.Encode(props{"id": r.ID, "text": evidence, "error": property(g, "fail-"+r.ID)["reason"]}))
				var response struct{ ID, Reviewer, Advice, Prompt string }
				read(&response)
				assert(response.ID == r.ID && response.Prompt != "" && response.Reviewer != "")
				assert(response.Advice == "KEEP_SEPARATE" || response.Advice == "MERGE" || response.Advice == "ASK")
				assert(evaluatePath(g, s, r.Sources) == r)
				atomicWrite(g, func(tx storage.Engine) {
					node(tx, "review-"+r.ID, "Review", props{"recorded": s.Recorded, "reviewer": response.Reviewer, "context": response.Prompt, "vote": response.Advice, "decision": "hold"}, 0)
					check(tx.CreateEdge(ctx, edge("reviewed-"+r.ID, "review-"+r.ID, "fail-"+r.ID, "REVIEWS", props{})))
				})
			}
		})
		stage(path, func(g storage.Engine) {
			for _, r := range results {
				assert(property(g, r.ID)["status"] == r.Status)
				if r.Status == "rejected" {
					assert(property(g, "review-"+r.ID)["decision"] == "hold")
				}
				for _, kind := range []string{"admit-", "current-"} {
					_, err := g.GetEdge(ctx, storage.EdgeID(kind+r.ID))
					if r.Status == "certain" {
						check(err)
					} else {
						assert(errors.Is(err, storage.ErrNotFound))
					}
				}
				if r.Status == "certain" && s.Prior != "" {
					admitted := fact(g, "admit-"+r.ID)
					start := admitted.Properties["lo"].(int64)
					end := admitted.Properties["hi"].(int64)
					assert(end-start == 60 && admitted.Properties["recorded"] == int64(s.Recorded))
					for _, k := range r.Sources {
						src := property(g, s.Version+"-"+k)
						assert(pathEpoch(int(src["lo"].(int64))) <= start && start <= pathEpoch(int(src["hi"].(int64))))
					}
					for _, probe := range []struct {
						rel  string
						want storage.ConstraintType
					}{
						{"SAME_SIGHTING", storage.ConstraintTemporal}, {"ACCEPTED", storage.ConstraintCardinality}} {
						id := "duplicate-" + probe.rel
						err := g.CreateEdge(ctx, edge(id, r.ID, s.Version, probe.rel, props{"lo": start, "hi": end, "version": r.ID}))
						var v *storage.ConstraintViolationError
						if !errors.As(err, &v) || v.Type != probe.want {
							t.Fatalf("duplicate %s %v, need %v", probe.rel, err, probe.want)
						}
						_, err = g.GetEdge(ctx, storage.EdgeID(id))
						assert(errors.Is(err, storage.ErrNotFound))
					}
					prior := fact(g, "revision-"+r.ID).EndNode
					assert(property(g, string(prior))["status"] == "rejected")
					assert(fact(g, "sup-"+s.Version).EndNode == storage.NodeID(s.Prior))
				}
			}
		})
		check(output.Encode(props{"done": s.Version, "rows": results}))
	}
}
