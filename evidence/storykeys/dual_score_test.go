//go:build storykeys

package storykeys

import (
	"os"
	"slices"
	"strconv"
	"testing"
)

func dialTargets(dir, grade, n string, qs []dialQuery) [][]string {
	var texts []string
	for _, q := range qs {
		texts = append(texts, q.Question)
	}
	var labels []struct{ IDs []string }
	var extra []string
	if n == "05" {
		load(blind, "05.questions", &extra)
		load(blind, "05.gold", &labels)
		if len(texts) != 1 || texts[0] != extra[5] {
			panic("regression drift")
		}
		return [][]string{labels[5].IDs}
	}
	if len(texts) != 32 {
		panic("missing questions")
	}
	needs := panelTargets(dir, grade, n, dual, texts[:28])
	load(dual, n+".dated", &extra)
	load(dual, n+".refs", &labels)
	if len(labels) != 4 || !slices.Equal(texts[28:], extra) {
		panic("date panel drift")
	}
	for _, l := range labels {
		needs = append(needs, l.IDs)
	}
	return needs
}

func (b blindCounts) scoreDials(group string, i int, r dialRead, need []string) {
	row := tally{"ordinal": i + 1, "need": len(need)}
	d := b.get(group + "/paths")
	d["walks"] += r.Walks
	d["empty"] += r.Empty
	d["activities"] += r.TopicScopes
	d["intents"] += r.IntentScopes
	d["days"] += r.DayScopes
	d["absent"] += r.AbsentKeys
	if r.IntentScopes == 0 {
		d["noIntent"]++
	}
	if r.DayScopes == 0 {
		d["noDay"]++
	}
	if len(r.Bodies) != 10 {
		panic("incomplete arms")
	}
	for k, got := range r.Bodies {
		m := b.get(group + "/" + k)
		m.measure(got, need, false)
		tmp := tally{}
		tmp.measure(got, need, false)
		row[k] = tmp["hits"]
		row[k+"Volume"] = len(got)
		primary := r.Bodies["primary"]
		if complete(primary, need) && !complete(got, need) {
			m["primaryWins"]++
		}
		if !complete(primary, need) && complete(got, need) {
			m["primaryLosses"]++
		}
		if k == "splitEqual" || k == "equal" {
			if len(primary) != len(got) {
				panic("unequal budget")
			}
		}
		if k != "topic" && k != "splitEqual" && k != "equal" {
			for _, id := range got {
				if !slices.Contains(primary, id) {
					panic("non-monotone delivery")
				}
			}
		}
	}
	b.Cases[group] = append(b.Cases[group], row)
}

func TestDualScore(t *testing.T) {
	dir, grade := os.Getenv("STORY_DIR"), os.Getenv("STORY_GRADE")
	if dir == "" || grade == "" || os.Getenv("DUAL_RUN") != "1" {
		t.Skip("scoring sealed deliveries only")
	}
	b := blindCounts{map[string]tally{}, map[string][]tally{}}
	for _, n := range []string{"01", "02", "05"} {
		var qs []dialQuery
		load(dir, "100K-"+n+".dials", &qs)
		needs := dialTargets(dir, grade, n, qs)
		var controls []dialRead
		for _, who := range []string{"A", "B"} {
			var reads []dialRead
			load(dir, who+n+".reads", &reads)
			if len(reads) != len(needs) {
				t.Fatal("missing deliveries")
			}
			for i, r := range reads {
				if controls != nil && (!slices.Equal(controls[i].Bodies["six"], r.Bodies["six"]) || !slices.Equal(controls[i].Bodies["split"], r.Bodies["split"])) {
					t.Fatal("seed drift")
				}
				pop := "fresh"
				switch {
				case n == "05":
					pop = "regression"
				case i >= 28:
					pop = "date"
				case i >= 8:
					pop = "replay"
				}
				if len(needs[i]) == 0 {
					if pop != "replay" {
						t.Fatal("no targets", pop)
					}
					if who == "A" {
						reason := "unmapped"
						if needs[i] == nil {
							reason = "abstain"
						}
						b.get("excluded/" + n)[reason]++
					}
					continue
				}
				b.scoreDials(pop+"/"+who, i, r, needs[i])
				if pop != "regression" {
					b.scoreDials(pop+"/"+who+n, i, r, needs[i])
				}
				if pop == "regression" || pop == "fresh" || pop == "date" {
					for _, k := range []string{"six", "split", "topic", "primary", "splitEqual", "noIntent", "noDay"} {
						for _, id := range needs[i] {
							if !slices.Contains(r.Bodies[k], id) {
								b.get("miss/" + pop + "/" + who + n + "/" + strconv.Itoa(i+1) + "/" + k)[id]++
							}
						}
					}
				}
			}
			controls = reads
		}
	}
	var fiction []result
	load(dir, "fiction.search", &fiction)
	targets := [][]string{{"r01", "r03", "r05", "r13"}, {"r07", "r08", "r09", "r19"}, {"r14"}}
	if len(fiction) != len(targets) {
		t.Fatal("fiction probes")
	}
	for i, r := range fiction {
		b.assess("fiction", r, targets[i])
	}
	save(dir, "dual.json", b)
}
