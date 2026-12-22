package main

import (
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

// Run in a separate process after the delivery files are frozen. No reader
// or model call is made here. Match distinct original IDs conservatively.
type gradeOnly struct {
	Turns     [][3]string
	Questions [][3]any
}
type targetSet struct{ Need, Focus []string }

func addresses(v any, dest map[string]bool) bool {
	switch x := v.(type) {
	case []any:
		if len(x) == 0 {
			return false
		}
		for _, a := range x {
			if !addresses(a, dest) {
				return false
			}
		}
	case map[string]any:
		if len(x) == 0 {
			return false
		}
		for _, a := range x {
			if !addresses(a, dest) {
				return false
			}
		}
	case nil:
		return false
	default:
		dest[fmt.Sprint(x)] = true
	}
	return true
}
func evaluateSet(r evidenceRead, need []string, m map[string]int) {
	m["questions"]++
	m["history"] += r.History
	if r.Opened {
		m["opened"]++
	}
	if len(r.Focus) > 0 {
		m["focused"]++
	}
	m["baseMessages"] += len(r.Base)
	m["firstMessages"] += len(r.First)
	if r.Lexical != nil {
		m["lexicalMessages"] += len(r.Lexical)
	}
	m["added"] += len(r.First) - len(r.Base)
	if len(need) == 0 {
		return
	}
	m["mapped"]++
	m["required"] += len(need)
	m["mappedMessages"] += len(r.First)
	if len(need) > len(r.First) {
		m["moreTargetsThanMessages"]++
	}
	if len(need) > 6 {
		m["moreThanSix"]++
	}
	if !slices.Equal(r.Base, r.First) {
		m["changedOrderOrMembership"]++
	}
	if r.Lexical != nil {
		lex, syn := true, true
		for _, id := range need {
			lex = lex && slices.Contains(r.Lexical, id)
			syn = syn && slices.Contains(r.First, id)
		}
		if lex && !syn {
			m["parserLoss"]++
		}
		if syn && !lex {
			m["parserWin"]++
		}
	}
	for name, ids := range map[string][]string{"base": r.Base, "first": r.First, "lexical": r.Lexical, "follow": r.Follow} {
		if ids == nil {
			continue
		}
		last, hits := 0, 0
		for _, id := range need {
			i := slices.Index(ids, id)
			if i >= 0 {
				hits++
				last = max(last, i+1)
			}
		}
		m[name+"Hits"] += hits
		if hits == 0 {
			m[name+"Zero"]++
		} else if hits < len(need) {
			m[name+"Partial"]++
		}
		if hits == len(need) {
			m[name+"Complete"]++
			if last <= 6 {
				m[name+"AtSix"]++
			}
			if last <= 1 {
				m[name+"AtOne"]++
			}
		}
	}
}
func TestPlanScores(t *testing.T) {
	root := os.Getenv("DIAL_GRADE")
	if root == "" {
		t.Skip("requires sealed deliveries and separate references")
	}
	var controls []targetSet
	readData(t, filepath.Join(root, "targets.json"), &controls)
	out := map[string]map[string]int{}
	group := func(k string) map[string]int {
		if out[k] == nil {
			out[k] = map[string]int{}
		}
		return out[k]
	}
	for _, panel := range []string{"frozen", "live"} {
		byHistory := map[string]map[string]int{}
		var all []evidenceRead
		readData(t, filepath.Join(root, panel+".json"), &all)
		seen := map[string]bool{}
		var tail *tails
		var last string
		var gold gradeOnly
		var index map[string][]string
		for _, r := range all {
			name := r.Scope
			tag := fmt.Sprintf("%s-%02d", name, r.Index)
			if seen[tag] {
				t.Fatal("duplicate", tag)
			}
			seen[tag] = true
			if panel == "live" && name != "beam" {
				m := group("live_" + name)
				var need []string
				switch name {
				case "controls":
					goal := controls[r.Index]
					need = goal.Need
					if slices.Equal(goal.Focus, r.Focus) {
						m["exactFocus"]++
					}
				case "witnesses":
					need = [][]string{{"r01", "r05"}, {"r14"}}[r.Index]
				default:
					id := fmt.Sprintf("r%02d", r.Index+1)
					need = []string{id}
					if target(r.Question) != id || len(r.First) != 1 {
						t.Fatal(tag, "scope")
					}
				}
				evaluateSet(r, need, m)
				continue
			}
			if name == "beam" {
				name = "100K-15"
			}
			if name != last {
				last = name
				if panel == "frozen" {
					tail = loadTail(t, root, name)
				}
				gold = gradeOnly{}
				readData(t, filepath.Join(root, "grade", name+".json"), &gold)
				var hashes map[string]string
				readData(t, filepath.Join(root, name+".json"), &hashes)
				index = map[string][]string{}
				if len(gold.Turns) != len(hashes) {
					t.Fatal(name, "source inventory", len(gold.Turns), len(hashes))
				}
				for _, v := range gold.Turns {
					if hashes[v[1]] != v[2] {
						t.Fatal(name, "source bytes", v[1])
					}
					index[v[0]] = append(index[v[0]], v[1])
				}
			}
			if len(gold.Turns) != r.History {
				t.Fatal("history count", tag)
			}
			ref := gold.Questions[r.Index]
			expected := ref[1].(string)
			if panel == "live" {
				expected = strings.TrimSpace(expected)
			}
			if expected != r.Question {
				t.Fatal(name, "question", r.Index)
			}
			category := ref[0].(string)
			raw := map[string]bool{}
			valid := addresses(ref[2], raw)
			var need []string
			if valid {
				for id := range raw {
					if len(index[id]) != 1 {
						need = nil
						break
					}
					need = append(need, index[id][0])
				}
			}
			status := "mapped"
			if category == "abstention" {
				status = "abstain"
				need = nil
			} else if len(need) == 0 {
				status = "unmapped"
			}
			if panel == "frozen" {
				tail.curve(t, r, need, group("curve"))
				if r.Lexical != nil {
					if byHistory[name] == nil {
						byHistory[name] = map[string]int{}
					}
					evaluateSet(r, need, byHistory[name])
				}
			}
			labels := []string{panel + "_BEAM"}
			if panel == "frozen" {
				size := "many"
				switch {
				case len(need) == 0:
					size = "none"
				case len(need) == 1:
					size = "one"
				case len(need) <= 6:
					size = "2to6"
				case len(need) <= 24:
					size = "7to24"
				}
				labels = append(labels, "targetCount_"+size)
				labels = append(labels, "split_"+strings.Split(name, "-")[0], "task_"+category)
			}
			for _, k := range labels {
				m := group(k)
				if status != "mapped" {
					m[status]++
				}
				evaluateSet(r, need, m)
			}
		}
		for _, m := range byHistory {
			p := group("pairedHistories")
			switch {
			case m["parserWin"] > m["parserLoss"]:
				p["gained"]++
			case m["parserWin"] < m["parserLoss"]:
				p["lost"]++
			default:
				p["tied"]++
			}
		}
	}
	if out["frozen_BEAM"]["questions"] != 2000 || out["live_BEAM"]["questions"] != 20 {
		t.Fatal("incomplete panel")
	}
	saveData(t, filepath.Join(root, "results.json"), out)
}
