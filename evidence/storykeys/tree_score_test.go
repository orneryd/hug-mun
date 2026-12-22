//go:build storykeys

package storykeys

import (
	"os"
	"slices"
	"strings"
	"testing"
)

func hierarchyLabels(dir, grade, n string, qs []dialQuery) [][]string {
	var texts []string
	for _, q := range qs {
		texts = append(texts, q.Question)
	}
	study := treeStudy
	if n == "07" || n == "17" || (strings.HasPrefix(n, "fiction") && os.Getenv("MULTI_RUN") == "1") {
		study = multiStudy
	}
	if n == "06" || n == "09" || (rankRun() && strings.HasPrefix(n, "fiction")) {
		study = rankStudy
	}
	if strings.HasPrefix(n, "fiction") {
		var held []string
		var gold []struct{ Early, Final []string }
		load(study, "fiction.questions", &held)
		load(study, "fiction.gold", &gold)
		if len(gold) != 8 || !slices.Equal(texts, held) {
			panic("fiction drift")
		}
		var needs [][]string
		for _, q := range gold {
			if n == "fiction19" {
				needs = append(needs, q.Early)
			} else {
				needs = append(needs, q.Final)
			}
		}
		return needs
	}
	if n == "01" || n == "02" {
		study = dual
	}
	return panelTargets(dir, grade, n, study, texts)
}

func (b blindCounts) scoreTree(group string, i int, r treeRead, need []string) {
	row := tally{"ordinal": i + 1, "need": len(need), "children": r.Children}
	paths := b.get(group + "/paths")
	paths["emptyWalks"] += r.Empty
	paths["walks"] += 2
	paths["children"] += r.Children
	if r.Selected == "" {
		paths["noParent"]++
	}
	arms := 6
	if os.Getenv("MULTI_RUN") == "1" {
		arms = 10
		row["parents"] = len(r.selection())
	}
	if rankRun() {
		arms = 14
	}
	if len(r.Bodies) != arms {
		panic("missing arm")
	}
	primary := r.Bodies["tree"]
	for k, ids := range r.Bodies {
		m := b.get(group + "/" + k)
		m.measure(ids, need, false)
		if arms >= 10 && complete(r.Bodies["multi"], need) != complete(ids, need) {
			if complete(ids, need) {
				m["multiLosses"]++
			} else {
				m["multiWins"]++
			}
		}
		one := tally{}
		one.measure(ids, need, false)
		row[k] = one["hits"]
		row[k+"Volume"] = len(ids)
		if complete(primary, need) && !complete(ids, need) {
			m["treeWins"]++
		}
		if !complete(primary, need) && complete(ids, need) {
			m["treeLosses"]++
		}
	}
	b.Cases[group] = append(b.Cases[group], row)
}

func TestTreeScore(t *testing.T) {
	dir, grade := os.Getenv("STORY_DIR"), os.Getenv("STORY_GRADE")
	if dir == "" || grade == "" || os.Getenv("TREE_RUN") != "1" {
		t.Skip("grade after capture")
	}
	b := blindCounts{map[string]tally{}, map[string][]tally{}}
	for _, n := range panels() {
		name := "100K-" + n
		fiction := strings.HasPrefix(n, "fiction")
		if fiction {
			name = "fiction"
		}
		var qs []dialQuery
		load(dir, name+".dials", &qs)
		need := hierarchyLabels(dir, grade, n, qs)
		var control []treeRead
		for _, who := range []string{"A", "B"} {
			panel := who + n
			var reads []treeRead
			load(dir, panel+".tree", &reads)
			if len(reads) != len(need) {
				t.Fatal(panel, "lost queries")
			}
			rows, rs, parents := treeInputs(t, dir, panel)
			owner := map[string]string{}
			for _, r := range rs {
				if p := parents[r.Claim.Entity]; p != "" {
					owner[r.Passage.Key] = p
				}
			}
			for j, p := range rows {
				if p.Speaker == "assistant" {
					owner[p.Key] = owner[rows[j-1].Key]
				}
			}
			for i, r := range reads {
				if control != nil && !slices.Equal(control[i].Bodies["six"], r.Bodies["six"]) {
					t.Fatal("seed drift")
				}
				pop := "fresh"
				if fiction {
					pop = n
				} else if i >= 8 {
					pop = "replay"
				}
				if n == "01" || n == "02" {
					if i < 8 {
						continue
					}
					pop = "legacy"
				}
				multi := os.Getenv("MULTI_RUN") == "1"
				if multi && (n == "08" || n == "13") {
					if i < 8 {
						pop = "prior"
					} else {
						pop = "priorReplay"
					}
				}
				if rankRun() && (n == "07" || n == "17") {
					if i < 8 {
						pop = "previous"
					} else {
						pop = "previousReplay"
					}
				}
				path := pop + "/" + who
				checks := b.get(path + "/audit")
				checks["requests"]++
				if multi {
					if len(r.Votes) != len(qs[i].Parts) {
						t.Fatal("missing aspect votes")
					}
					r.auditMulti(checks, need[i], owner)
				}
				checks["emptyWalks"] += r.Empty
				if r.Selected == "" {
					checks["noParent"]++
				}
				for _, arm := range r.Bodies {
					for _, id := range arm {
						if _, ok := owner[id]; !ok {
							t.Fatal("invisible message", panel, i, id)
						}
					}
				}
				for _, id := range r.Bodies["dials"] {
					if !slices.Contains(r.Bodies["tree"], id) {
						t.Fatal("displacement")
					}
				}
				for _, id := range r.Bodies["tree"] {
					if !slices.Contains(r.Bodies["all"], id) {
						t.Fatal("outside full expansion")
					}
					if !slices.Contains(r.Bodies["dials"], id) {
						checks["added"]++
						if owner[id] != r.Selected || r.Selected == "" {
							t.Fatal("cross-parent addition")
						}
					}
				}
				if len(need[i]) == 0 {
					if fiction {
						checks["unknown"]++
						if multi {
							checks["unknownMultiCandidates"] += len(r.Bodies["multi"])
							if rankRun() {
								checks["unknownRankedCandidates"] += len(r.Bodies["ranked"])
							}
						}
						checks["unknownCandidates"] += len(r.Bodies["tree"])
					} else if pop == "fresh" {
						t.Fatal("empty fresh target")
					} else if need[i] == nil {
						checks["abstain"]++
					} else {
						checks["unmapped"]++
					}
					continue
				}
				matches := false
				for _, id := range need[i] {
					if owner[id] == "" {
						t.Fatal("bad label", panel, i, id)
					}
					if r.Selected == owner[id] {
						matches = true
					}
					if !slices.Contains(r.Bodies["tree"], id) {
						switch {
						case r.Selected == "":
							checks["missUnbound"]++
						case owner[id] != r.Selected:
							checks["missOtherParent"]++
						default:
							checks["missInterior"]++
						}
					}
				}
				if r.Selected != "" && !matches {
					checks["offTarget"]++
				}
				b.scoreTree(path, i, r, need[i])
				if !fiction {
					b.scoreTree(pop+"/"+panel, i, r, need[i])
				}
			}
			control = reads
		}
	}
	save(dir, "tree.json", b)
}
