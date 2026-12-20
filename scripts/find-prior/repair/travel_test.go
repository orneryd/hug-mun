package main

import (
	"encoding/csv"
	"fmt"
	"os"
	"strings"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type travelError struct {
	ID, Report, Place, Stage, Error string
	Cut, Lo, Hi, Histories          int
}

// TestTravelReview records independent counterfactuals against a sealed archive.
// A recommendation cannot modify any membership, even when a model says CORRECT.
func TestTravelReview(t *testing.T) {
	if os.Getenv("TRAVEL_REVIEW") != "1" {
		t.Skip("requires a JSONL reviewer")
	}
	var cases []travelError
	read(&cases)
	assert(len(cases) > 0)
	_, path, stream := buildGroups(t)
	currentRev := partID(stream.Revisions[len(stream.Revisions)-1].Tick)
	stage(path, func(g storage.Engine) {
		e := cypher.NewStorageExecutor(g)
		query(e, "CREATE CONSTRAINT advice_once FOR ()-[r:DISPOSITION]->() REQUIRE MAX COUNT 1", nil)
		for _, c := range cases {
			assert(c.Error == "NO_FEASIBLE_HISTORY" && c.Histories == 0 && c.Lo <= c.Hi && c.Hi <= c.Cut)
			target := partID(c.Cut) + "-" + c.Report
			assert(property(g, target)["source"] == c.Report)
			atomicWrite(g, func(tx storage.Engine) {
				node(tx, c.ID, "TravelProposal", props{"caseID": c.ID, "synthetic": true, "scenario": c.Stage, "lo": groupTime(c.Lo), "hi": groupTime(c.Hi), "place": c.Place, "recorded": groupTime(c.Cut + 1)}, 0)
				check(tx.CreateEdge(ctx, edge(c.ID+"prior", c.ID, target, "CHALLENGES", props{})))
				node(tx, c.ID+"failure", "TravelError", props{"reason": c.Error, "recorded": groupTime(c.Cut + 1)}, 0)
				check(tx.CreateEdge(ctx, edge(c.ID+"error", c.ID, c.ID+"failure", "REJECTED_FOR", props{})))
			})
		}
	})
	labels := make(map[string]string)
	stage(path, func(g storage.Engine) {
		for _, c := range cases {
			p := property(g, c.ID)
			reading := string(fact(g, c.ID+"prior").EndNode)
			source := string(fact(g, reading+"source").EndNode)
			assert(source == c.Report && reading == partID(c.Cut)+"-"+source)
			err := property(g, string(fact(g, c.ID+"error").EndNode))["reason"]
			check(output.Encode(props{"review": c.ID, "prior": property(g, source)["content"], "error": err,
				"incoming": fmt.Sprintf("Proposed correction to %s. Location code %s, possible time %s through %s inclusive.", source, p["place"], p["lo"], p["hi"])}))
			var label string
			read(&label)
			assert(label == "HOLD" || label == "DUPLICATE" || label == "CORRECT")
			labels[c.ID] = label
			atomicWrite(g, func(tx storage.Engine) {
				node(tx, c.ID+"review", "TravelReview", props{"advice": label, "decision": "HELD", "recorded": groupTime(c.Cut + 2), "reviewer": os.Getenv("TRAVEL_REVIEWER")}, 0)
				check(tx.CreateEdge(ctx, edge(c.ID+"decision", c.ID, c.ID+"review", "DISPOSITION", props{})))
			})
		}
	})
	if file := os.Getenv("TRAVEL_CORES"); file != "" {
		auditConflicts(path, cases, file)
		// Preserve a closed, task-owned database for inspection. Never replace a store.
		if snapshot := os.Getenv("TRAVEL_SNAPSHOT"); snapshot != "" {
			check(os.Mkdir(snapshot, 0700))
			check(os.CopyFS(snapshot, os.DirFS(path)))
			path = snapshot
		}
	}
	stage(path, func(g storage.Engine) {
		assert(current(g) == currentRev)
		exec := cypher.NewStorageExecutor(g)
		decisions := query(exec, "MATCH (p:TravelProposal)-[:DISPOSITION]->(v:TravelReview) RETURN p.caseID,v.advice,v.decision", nil)
		assert(len(decisions) == len(cases))
		for _, row := range decisions {
			assert(row[2] == "HELD" && labels[row[0].(string)] == row[1])
		}
		first := cases[0].ID
		rejectGroupConflict(g, edge("repeatDisposition", first, first+"review", "DISPOSITION", props{}), storage.ConstraintCardinality)
		n := 0
		for _, p := range stream.Revisions {
			for _, m := range p.Members {
				id := partID(p.Tick) + "-" + m.ID
				assert(string(fact(g, id+"member").EndNode) == "group-"+partID(p.Tick)+"-"+m.Group)
				n++
			}
		}
		assert(n > 0)
		for _, c := range cases {
			p := property(g, c.ID)
			assert(p["lo"] == groupTime(c.Lo) && p["hi"] == groupTime(c.Hi) && p["place"] == c.Place && p["recorded"] == groupTime(c.Cut+1))
			v := property(g, string(fact(g, c.ID+"decision").EndNode))
			assert(v["advice"] == labels[c.ID] && v["decision"] == "HELD" && v["recorded"] == groupTime(c.Cut+2))
			assert(property(g, string(fact(g, c.ID+"error").EndNode))["reason"] == c.Error)
			check(output.Encode(props{"id": c.ID, "advice": v["advice"], "decision": v["decision"], "members": n, "stage": c.Stage}))
		}
	})
}

// auditConflicts runs after review. Each error may have more than one sufficient
// explanation. The proposed reading occupies the old reading's slot in each.
func auditConflicts(path string, cases []travelError, file string) {
	f, err := os.Open(file)
	check(err)
	rows, err := csv.NewReader(f).ReadAll()
	check(err)
	check(f.Close())
	assert(len(rows) == len(cases)+1)
	expected := map[storage.EdgeID]map[storage.EdgeID]bool{}
	stage(path, func(g storage.Engine) {
		for n, c := range cases {
			row := rows[n+1]
			assert(row[0] == c.ID && row[1] == c.Stage && row[2] == c.Report && row[3] != "")
			atomicWrite(g, func(tx storage.Engine) {
				for j, names := range row[3:5] {
					if names == "" {
						continue
					}
					key := storage.EdgeID(fmt.Sprintf("%s-core%d", c.ID, j))
					e := edgelink.Link{ID: key, Type: "EXPLAINED_BY", From: storage.EdgeID(c.ID + "error"), To: storage.EdgeID(c.ID + "prior"), Properties: props{"scope": partID(c.Cut)}}
					check(e.Create(ctx, tx))
					want := map[storage.EdgeID]bool{}
					for k, report := range strings.Fields(names) {
						target := storage.EdgeID(partID(c.Cut) + "-" + report + "source")
						assert(!want[target])
						want[target] = true
						ref := edgelink.Link{ID: storage.EdgeID(fmt.Sprintf("%s-term%d", key, k)), Type: "USES_READING", From: key, To: target, Properties: props{"replacement": report == c.Report}}
						check(ref.Create(ctx, tx))
					}
					assert(want[storage.EdgeID(partID(c.Cut)+"-"+c.Report+"source")])
					expected[key] = want
				}
			})
		}
	})
	groups, links := 0, 0
	stage(path, func(g storage.Engine) {
		for _, c := range cases {
			explanations, err := edgelink.Read(ctx, g, storage.EdgeID(c.ID+"error"), "EXPLAINED_BY", false)
			check(err)
			assert(len(explanations) > 0)
			for _, p := range explanations {
				assert(p.Target.ID == storage.EdgeID(c.ID+"prior") && p.Relation.Properties["scope"] == partID(c.Cut))
				wanted := expected[p.Relation.ID]
				terms, err := edgelink.Read(ctx, g, p.Relation.ID, "USES_READING", false)
				check(err)
				assert(len(wanted) > 0 && len(terms) == len(wanted))
				for _, term := range terms {
					assert(wanted[term.Target.ID])
					assert(term.Relation.Properties["replacement"] == (string(term.Target.EndNode) == c.Report))
					delete(wanted, term.Target.ID)
					links++
				}
				delete(expected, p.Relation.ID)
				groups++
			}
		}
	})
	assert(len(expected) == 0)
	fmt.Fprintf(os.Stderr, "audit recovered %d conflict sets and %d reading links\n", groups, links)
}
