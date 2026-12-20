package main

import (
	"encoding/csv"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/storage"
)

// groupReading describes one provisional assignment. Group keys are local to a
// revision. Two equal sets of possible names do not imply shared identity.
type groupReading struct {
	ID, Group, Names, Pattern, Place string
	Received, Lo, Hi                 int
}
type partition struct {
	Tick, Worlds   int
	Change, Report string
	Members        []groupReading
}
type groupStream struct {
	Sources   map[string]string
	Revisions []partition
}

func groupTime(tick int) string {
	return time.Date(2026, 1, 16, 4, tick, 0, 0, time.UTC).Format(time.RFC3339)
}
func partID(tick int) string { return fmt.Sprintf("rev%d", tick) }

func validatePartition(p partition, before *partition) {
	assert(p.Worlds > 0 && len(p.Members) > 0 && p.Tick < 100)
	old := map[string]groupReading{}
	if before != nil {
		assert(before.Tick < p.Tick)
		for _, m := range before.Members {
			old[m.ID] = m
		}
	}
	seen := map[string]groupReading{}
	for _, m := range p.Members {
		_, dup := seen[m.ID]
		assert(!dup && m.ID != "" && m.Lo <= m.Hi && m.Received <= p.Tick && m.Names != "")
		seen[m.ID] = m
		lead, ok := seen[m.Group]
		assert(ok && lead.Group == m.Group && lead.Names == m.Names)
		prior, exists := old[m.ID]
		if !exists {
			assert(p.Change == "receipt" && m.ID == p.Report && m.Received == p.Tick)
		} else {
			assert(prior.Received == m.Received && prior.Place == m.Place && prior.Lo == m.Lo && prior.Hi == m.Hi)
			assert((prior.Pattern != m.Pattern) == (m.ID == p.Report))
			delete(old, m.ID)
		}
	}
	_, ok := seen[p.Report]
	assert(ok && len(old) == 0)
}

func commitPartition(g storage.Engine, p partition, before *partition, sources map[string]string) {
	validatePartition(p, before)
	v := partID(p.Tick)
	at := groupTime(p.Tick)
	if before != nil {
		assert(current(g) == partID(before.Tick))
	}
	atomicWrite(g, func(tx storage.Engine) {
		node(tx, v, "Partition", props{"rev": v, "recorded": at, "worlds": int64(p.Worlds), "change": p.Change, "subject": p.Report}, 0)
		if p.Change == "receipt" {
			assert(sources[p.Report] != "")
			node(tx, p.Report, "Account", props{"content": sources[p.Report], "received": at}, 0)
		} else {
			assert(p.Change == "withdraw" || p.Change == "restore")
			check(tx.CreateEdge(ctx, edge(v+"changes", v, p.Report, "RECONSIDERS", props{"recorded": at, "synthetic": true})))
		}
		if before != nil {
			prev := partID(before.Tick)
			r := fact(tx, "window"+prev)
			after := *r
			after.Properties = maps.Clone(r.Properties)
			after.Properties["hi"] = at
			check(tx.UpdateEdge(ctx, storage.EdgeUpdateRequest{Before: r, After: &after}))
			check(tx.CreateEdge(ctx, edge(v+"prev", v, prev, "BASED_ON", props{})))
		}
		check(tx.CreateEdge(ctx, edge("window"+v, "slot", v, "WINDOW", props{"stream": "reports", "lo": at, "hi": groupTime(100)})))
		for _, m := range p.Members {
			id := v + "-" + m.ID
			if m.Group == m.ID {
				node(tx, "group-"+id, "Cohort", props{"rev": v, "anchor": m.Group}, 0)
			}
			node(tx, id, "Reading", props{"rev": v, "source": m.ID, "names": m.Names, "fragment": m.Pattern, "place": m.Place, "earliest": int64(m.Lo), "latest": int64(m.Hi)}, 0)
			check(tx.CreateEdge(ctx, edge(id+"source", id, m.ID, "FROM_ACCOUNT", props{})))
			check(tx.CreateEdge(ctx, edge(id+"scope", v, id, "INCLUDES", props{})))
			check(tx.CreateEdge(ctx, edge(id+"member", id, "group-"+v+"-"+m.Group, "IN_GROUP", props{"recorded": at})))
			if before != nil && m.Received < p.Tick {
				old := partID(before.Tick) + "-" + m.ID + "member"
				step := edgelink.Link{ID: storage.EdgeID(id + "back"), Type: "REVISES_MEMBERSHIP", From: storage.EdgeID(id + "member"), To: storage.EdgeID(old), Properties: props{"recorded": at}}
				check(step.Create(ctx, tx))
			}
		}
		if before == nil {
			check(tx.CreateEdge(ctx, edge("live", "slot", v, "CURRENT", props{})))
			return
		}
		ptr := fact(tx, "live")
		assert(string(ptr.EndNode) == partID(before.Tick))
		moved := *ptr
		moved.EndNode = storage.NodeID(v)
		check(tx.UpdateEdge(ctx, storage.EdgeUpdateRequest{Before: ptr, After: &moved}))
	})
}

func rejectGroupConflict(g storage.Engine, attempt *storage.Edge, want storage.ConstraintType) {
	var problem *storage.ConstraintViolationError
	err := g.CreateEdge(ctx, attempt)
	if !errors.As(err, &problem) || problem.Type != want {
		panic(fmt.Sprintf("wanted %v, got %v", want, err))
	}
	_, err = g.GetEdge(ctx, attempt.ID)
	assert(errors.Is(err, storage.ErrNotFound))
}

func buildGroups(t *testing.T) (string, string, groupStream) {
	dir := os.Getenv("GROUP_RUN")
	if dir == "" {
		t.Skip("supply a sealed synthetic stream with GROUP_RUN")
	}
	data, err := os.ReadFile(filepath.Join(dir, "revisions.json"))
	check(err)
	var stream groupStream
	check(json.Unmarshal(data, &stream))
	path := t.TempDir()
	stage(path, func(g storage.Engine) {
		e := cypher.NewStorageExecutor(g)
		node(g, "slot", "ReviewStream", props{"name": "reports"}, 0)
		query(e, "CREATE CONSTRAINT one_live FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1", nil)
		query(e, "CREATE CONSTRAINT one_group FOR ()-[r:IN_GROUP]->() REQUIRE MAX COUNT 1", nil)
		query(e, "CREATE CONSTRAINT one_window FOR ()-[r:WINDOW]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.stream", nil)
		var last *partition
		for i, p := range stream.Revisions {
			commitPartition(g, p, last, stream.Sources)
			assert(current(g) == partID(p.Tick))
			last = &stream.Revisions[i]
		}
		first := stream.Revisions[0]
		f := partID(first.Tick)
		rejectGroupConflict(g, edge("old", "slot", f, "CURRENT", props{}), storage.ConstraintCardinality)
		rejectGroupConflict(g, edge("overlap", "slot", f, "WINDOW", props{"stream": "reports", "lo": groupTime(first.Tick), "hi": groupTime(first.Tick + 1)}), storage.ConstraintTemporal)
		r := fact(g, f+"-"+first.Report+"member")
		rejectGroupConflict(g, edge("duplicate", string(r.StartNode), string(r.EndNode), "IN_GROUP", props{}), storage.ConstraintCardinality)
	})
	return dir, path, stream
}

func TestProvisionalGroups(t *testing.T) {
	dir, path, stream := buildGroups(t)
	recovered := map[string]map[string]string{}
	stage(path, func(g storage.Engine) {
		e := cypher.NewStorageExecutor(g)
		read := func(tick int) [][]any {
			return query(e, "MATCH (:ReviewStream)-[w:WINDOW]->(v:Partition) WHERE w.lo <= $at AND w.hi > $at RETURN v.rev", props{"at": groupTime(tick)})
		}
		assert(len(read(stream.Revisions[0].Tick-1)) == 0)
		for i, p := range stream.Revisions {
			v := partID(p.Tick)
			rows := read(p.Tick)
			if len(rows) != 1 || rows[0][0] != v {
				t.Fatalf("cut %d got %v", p.Tick, rows)
			}
			if i > 0 {
				prior := read(p.Tick - 1)
				assert(len(prior) == 1 && prior[0][0] == partID(stream.Revisions[i-1].Tick))
			}
			got := map[string]string{}
			members := query(e, "MATCH (r:Reading {rev:$rev})-[:IN_GROUP]->(c:Cohort) RETURN r.source,c.anchor,c.rev", props{"rev": v})
			assert(len(members) == len(p.Members))
			for _, r := range members {
				k := r[0].(string)
				assert(got[k] == "" && r[2] == v)
				got[k] = r[1].(string)
			}
			for _, m := range p.Members {
				id := v + "-" + m.ID
				assert(got[m.ID] == m.Group && property(g, id)["fragment"] == m.Pattern && property(g, m.ID)["content"] == stream.Sources[m.ID])
				paths, err := edgelink.Read(ctx, g, storage.EdgeID(id+"member"), "REVISES_MEMBERSHIP", false)
				check(err)
				if m.Received == p.Tick {
					assert(len(paths) == 0)
				} else {
					assert(len(paths) == 1 && string(paths[0].Target.ID) == partID(stream.Revisions[i-1].Tick)+"-"+m.ID+"member")
				}
			}
			recovered[v] = got
		}
		assert(current(g) == partID(stream.Revisions[len(stream.Revisions)-1].Tick))
	})
	raw, err := json.Marshal(recovered)
	check(err)
	check(os.WriteFile(filepath.Join(dir, "recovered.json"), raw, 0600))
}

// The first projection joins membership edges. Each second projection runs
// from that link to one underlying observation. A rule fires only when every
// projected observation in it was withdrawn at this same evidence revision.
func TestGroupConditions(t *testing.T) {
	dir, path, stream := buildGroups(t)
	var snapshot partition
	for _, p := range stream.Revisions {
		if p.Change == "receipt" {
			snapshot = p
		}
	}
	rev := partID(snapshot.Tick)
	prefix := rev + "-"
	f, err := os.Open(filepath.Join(dir, "minimal.csv"))
	check(err)
	rows, err := csv.NewReader(f).ReadAll()
	check(err)
	check(f.Close())
	assert(len(rows) > 1 && strings.Join(rows[0], ",") == "a,b,count,withdrawn")
	stage(path, func(g storage.Engine) {
		atomicWrite(g, func(tx storage.Engine) {
			for n, row := range rows[1:] {
				id := storage.EdgeID(fmt.Sprintf("split%d", n))
				size, err := strconv.Atoi(row[2])
				check(err)
				assert(size == len(strings.Fields(row[3])) && size > 0)
				rule := edgelink.Link{ID: id, Type: "CAN_SPLIT", From: storage.EdgeID(prefix + row[0] + "member"), To: storage.EdgeID(prefix + row[1] + "member"), Properties: props{"rev": rev, "size": int64(size)}}
				check(rule.Create(ctx, tx))
				for j, k := range strings.Fields(row[3]) {
					dep := edgelink.Link{ID: storage.EdgeID(fmt.Sprintf("input%d-%d", n, j)), Type: "IF_WITHDRAWN", From: id, To: storage.EdgeID(prefix + k + "source"), Properties: props{"rev": rev}}
					check(dep.Create(ctx, tx))
				}
			}
		})
	})
	type condition struct{ need, remove uint64 }
	var rules []condition
	var choices int
	stage(path, func(g storage.Engine) {
		exec := cypher.NewStorageExecutor(g)
		// Scope the lookup to the last actual receipt, before any synthetic withdrawals.
		got := query(exec, "MATCH (r:Reading {rev:$rev})-[:IN_GROUP]->(c:Cohort) RETURN r.source,r.fragment,c.anchor", props{"rev": rev})
		assert(len(got) == len(snapshot.Members))
		groups := map[string]string{}
		var codes, keys []string
		for _, r := range got {
			id := r[0].(string)
			keys = append(keys, id)
			groups[id] = r[2].(string)
			if strings.Trim(r[1].(string), "?") != "" {
				codes = append(codes, id)
			}
		}
		sort.Strings(keys)
		sort.Strings(codes)
		assert(len(codes) == 14)
		bits := map[string]uint64{}
		for i, k := range codes {
			bits[k] = uint64(1) << i
		}
		pairs := map[[2]string]uint64{}
		for i, a := range keys {
			for _, b := range keys[i+1:] {
				if groups[a] == groups[b] {
					assert(len(pairs) < 64)
					pairs[[2]string{a, b}] = uint64(1) << len(pairs)
				}
			}
		}
		choices = len(pairs)
		for _, a := range keys {
			paths, err := edgelink.Read(ctx, g, storage.EdgeID(prefix+a+"member"), "CAN_SPLIT", false)
			check(err)
			for _, p := range paths {
				assert(p.Relation.Properties["rev"] == rev)
				b := property(g, string(p.Target.StartNode))["source"].(string)
				assert(p.Target.ID == storage.EdgeID(prefix+b+"member"))
				loss := pairs[[2]string{a, b}]
				assert(loss != 0)
				inputs, err := edgelink.Read(ctx, g, p.Relation.ID, "IF_WITHDRAWN", false)
				check(err)
				assert(len(inputs) > 0 && int64(len(inputs)) == p.Relation.Properties["size"])
				var need uint64
				for _, dep := range inputs {
					id := string(dep.Target.EndNode)
					assert(dep.Relation.Properties["rev"] == rev && dep.Target.ID == storage.EdgeID(prefix+id+"source") && bits[id] != 0 && need&bits[id] == 0)
					need |= bits[id]
				}
				rules = append(rules, condition{need, loss})
			}
		}
		assert(len(rules) == len(rows)-1)
		// Querying the next revision must not return historical rules by node proximity.
		later := partID(snapshot.Tick + 1)
		for _, a := range keys {
			paths, err := edgelink.Read(ctx, g, storage.EdgeID(later+"-"+a+"member"), "CAN_SPLIT", false)
			check(err)
			assert(len(paths) == 0)
		}
	})
	// Read the brute-force results only after recovering all dependencies.
	buf, err := os.ReadFile(filepath.Join(dir, "decisions.json"))
	check(err)
	var expected []uint64
	check(json.Unmarshal(buf, &expected))
	assert(choices == 33 && len(expected) == 1<<14)
	for mask, want := range expected {
		var invalid uint64
		for _, r := range rules {
			if uint64(mask)&r.need == r.need {
				invalid |= r.remove
			}
		}
		if invalid != want {
			t.Fatalf("subset %d lost %b, expected %b", mask, invalid, want)
		}
	}
	t.Logf("%d rules, %d subsets, %d pair decisions", len(rules), len(expected), len(expected)*choices)
}
