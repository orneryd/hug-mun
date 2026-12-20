package main

import (
	"encoding/csv"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type clarification struct {
	ID, Subject, Detail, Extra, Place, Stage string
	Cut, Lo, Hi                              int
	Related                                  []string
	Error                                    bool
}

func (c clarification) route(source string) string {
	// Synthetic source authority comes from the fixture, never a model vote.
	if source == "third_party" {
		return "HOLD"
	}
	if source != "reporter" {
		panic("missing source control")
	}
	if c.Error {
		return "ASK " + c.Subject
	}
	return "CHECK"
}

// TestClarificationArchive records advice on independent scenarios, never on
// the trusted timeline. Reopen after each stage, and verify exact evidence IDs.
func TestClarificationArchive(t *testing.T) {
	root := os.Getenv("CLARIFY_RUN")
	if root == "" {
		t.Skip("needs the frozen synthetic requests")
	}
	dir, path, stream := buildGroups(t)
	assert(dir == filepath.Join(root, "vehiclesRun"))
	var samples []clarification
	data, err := os.ReadFile(filepath.Join(root, "requests.json"))
	check(err)
	check(json.Unmarshal(data, &samples))
	assert(len(samples) > 0)
	var origins map[string]string
	metadata, err := os.ReadFile(filepath.Join(root, "origins.json"))
	check(err)
	check(json.Unmarshal(metadata, &origins))
	assert(len(origins) == len(samples))
	currentID := partID(stream.Revisions[len(stream.Revisions)-1].Tick)
	stage(path, func(g storage.Engine) {
		exec := cypher.NewStorageExecutor(g)
		query(exec, "CREATE CONSTRAINT one_route FOR ()-[r:ROUTE]->() REQUIRE MAX COUNT 1", nil)
		for _, c := range samples {
			assert(c.Lo <= c.Hi && c.Hi <= c.Cut)
			anchor := partID(c.Cut) + "-" + c.Subject
			assert(property(g, anchor)["source"] == c.Subject)
			assert(strings.HasPrefix(c.Detail, "Original "+c.Subject+": "+property(g, c.Subject)["content"].(string)+"\n"))
			atomicWrite(g, func(tx storage.Engine) {
				state := "FEASIBLE"
				if c.Error {
					state = "NO_FEASIBLE_HISTORY"
				}
				node(tx, c.ID, "ReviewCase", props{"caseID": c.ID, "reason": state, "sourceRole": origins[c.ID], "recorded": groupTime(c.Cut + 1), "lo": groupTime(c.Lo), "hi": groupTime(c.Hi), "place": c.Place, "detail": c.Detail, "additional": c.Extra, "synthetic": true}, 0)
				check(tx.CreateEdge(ctx, edge(c.ID+"base", c.ID, anchor, "SEEKS_REVISION", props{})))
				for j, report := range c.Related {
					ref := edgelink.Link{ID: storage.EdgeID(fmt.Sprintf("%s-e%d", c.ID, j)), Type: "CHECK_WITH", From: storage.EdgeID(c.ID + "base"), To: storage.EdgeID(partID(c.Cut) + "-" + report + "source"), Properties: props{"cut": int64(c.Cut)}}
					check(ref.Create(ctx, tx))
				}
			})
		}
	})
	votes := map[string]string{}
	for _, file := range []string{"votes.csv", "letters/votes.csv"} {
		f, err := os.Open(filepath.Join(root, file))
		check(err)
		rows, err := csv.NewReader(f).ReadAll()
		check(err)
		check(f.Close())
		for _, r := range rows[1:] {
			key := r[0] + "-" + r[1]
			if file != "votes.csv" {
				key += "-" + r[3]
			}
			assert(votes[key] == "" && r[2] != "")
			votes[key] = r[2]
		}
	}
	assert(len(votes) == 8*len(samples))
	stage(path, func(g storage.Engine) {
		for _, c := range samples {
			evidence, err := edgelink.Read(ctx, g, storage.EdgeID(c.ID+"base"), "CHECK_WITH", false)
			check(err)
			assert(len(evidence) == len(c.Related))
			seen := map[string]bool{}
			for _, r := range evidence {
				report := string(r.Target.EndNode)
				assert(!seen[report] && r.Target.ID == storage.EdgeID(partID(c.Cut)+"-"+report+"source"))
				seen[report] = true
			}
			for _, s := range c.Related {
				assert(seen[s])
			}
			atomicWrite(g, func(tx storage.Engine) {
				for _, arm := range []string{"short", "evidence"} {
					for _, suffix := range []string{"", "-0", "-1", "-2"} {
						id := c.ID + "-" + arm + suffix
						assert(votes[id] != "")
						node(tx, id, "Advice", props{"arm": arm, "rotation": suffix, "advice": votes[id], "recorded": groupTime(c.Cut + 2)}, 0)
						check(tx.CreateEdge(ctx, edge(id+"vote", c.ID, id, "REVIEWED", props{})))
					}
				}
				node(tx, c.ID+"policy", "Routing", props{"outcome": c.route(origins[c.ID]), "recorded": groupTime(c.Cut + 2)}, 0)
				check(tx.CreateEdge(ctx, edge(c.ID+"decision", c.ID, c.ID+"policy", "ROUTE", props{})))
			})
		}
	})
	snapshot := os.Getenv("CLARIFY_DEST")
	if snapshot != "" {
		check(os.Mkdir(snapshot, 0700))
		check(os.CopyFS(snapshot, os.DirFS(path)))
		path = snapshot
	}
	stage(path, func(g storage.Engine) {
		assert(current(g) == currentID)
		exec := cypher.NewStorageExecutor(g)
		rows := query(exec, "MATCH (p:ReviewCase)-[:ROUTE]->(r:Routing) RETURN p.caseID,r.outcome", nil)
		routes := map[string]string{}
		for _, r := range rows {
			routes[r[0].(string)] = r[1].(string)
		}
		assert(len(rows) == len(samples) && len(routes) == len(samples))
		for _, c := range samples {
			assert(routes[c.ID] == c.route(origins[c.ID]))
			p := property(g, c.ID)
			assert(p["detail"] == c.Detail && p["additional"] == c.Extra && p["lo"] == groupTime(c.Lo) && p["hi"] == groupTime(c.Hi))
			if c.Error {
				assert(p["reason"] == "NO_FEASIBLE_HISTORY")
			}
			links, err := g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: storage.NodeID(c.ID), Types: []string{"REVIEWED"}})
			check(err)
			assert(len(links) == 8)
			for _, e := range links {
				id := string(e.EndNode)
				assert(strings.HasPrefix(id, c.ID+"-") && votes[id] == property(g, id)["advice"])
				delete(votes, id)
			}
		}
		assert(len(votes) == 0)
		id := samples[0].ID
		rejectGroupConflict(g, edge("anotherRoute", id, id+"policy", "ROUTE", props{}), storage.ConstraintCardinality)
		for _, p := range stream.Revisions {
			for _, m := range p.Members {
				prefix := partID(p.Tick) + "-"
				assert(string(fact(g, prefix+m.ID+"member").EndNode) == "group-"+prefix+m.Group)
			}
		}
		t.Logf("verified %d proposals, %d votes and %d revisions", len(samples), len(samples)*8, len(stream.Revisions))
	})
}
