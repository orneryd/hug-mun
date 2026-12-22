//go:build storykeys

package storykeys

import (
	"os"
	"slices"
	"testing"
)

type blindCounts struct {
	Totals map[string]tally
	Cases  map[string][]tally
}

func (b blindCounts) get(key string) tally {
	if b.Totals[key] == nil {
		b.Totals[key] = tally{}
	}
	return b.Totals[key]
}

func (b blindCounts) assess(name string, r result, need []string) {
	if len(need) == 0 || len(r.Sealed) != len(r.Equal) {
		panic("missing target or unmatched volume")
	}
	row := tally{}
	for label, got := range map[string][]string{"flat": r.Flat, "guided": r.Guided, "direct": r.Direct, "sealed": r.Sealed, "equal": r.Equal} {
		tmp := tally{}
		tmp.measure(got, need, false)
		row[label] = tmp["hits"]
		row[label+"Volume"] = len(got)
		b.get(name+"/"+label).measure(got, need, false)
	}
	row["need"] = len(need)
	b.Cases[name] = append(b.Cases[name], row)
	delta := b.get(name + "/paired")
	delta["walks"] += r.Walks
	delta["empty"] += r.Empty
	delta["streams"] += r.Streams
	if complete(r.Sealed, need) && !complete(r.Equal, need) {
		delta["win"]++
	}
	if !complete(r.Sealed, need) && complete(r.Equal, need) {
		delta["loss"]++
	}
}

func blindTargets(dir, grade, suffix string) [][]string {
	var qs []string
	load(dir, "100K-"+suffix+".questions", &qs)
	return panelTargets(dir, grade, suffix, blind, qs)
}

func panelTargets(dir, grade, suffix, fixtures string, qs []string) [][]string {
	name := "100K-" + suffix
	var original struct {
		Turns     [][3]string
		Questions [][3]any
	}
	var fresh []struct{ IDs []string }
	var held []string
	load(grade, name+".json", &original)
	load(fixtures, suffix+".gold", &fresh)
	load(fixtures, suffix+".questions", &held)

	rows := sources(dir, name)
	if len(qs) != 28 || len(original.Questions) != 20 || len(original.Turns) != len(rows) || len(fresh) != 8 || !slices.Equal(qs[:8], held) {
		panic("panel drift")
	}
	index := map[string][]string{}
	for i, p := range rows {
		v := original.Turns[i]
		if v[1] != p.Key || v[2] != p.SHA256 {
			panic("source drift")
		}
		index[v[0]] = append(index[v[0]], p.Key)
	}
	var needs [][]string
	for _, item := range fresh {
		needs = append(needs, item.IDs)
	}
	for i, q := range original.Questions {
		if q[1] != qs[i+8] {
			panic("question drift")
		}
		if q[0] == "abstention" {
			needs = append(needs, nil)
			continue
		}
		seen := map[string]bool{}
		ids := []string{}
		if flatten(q[2], seen) {
			for k := range seen {
				if len(index[k]) != 1 {
					ids = []string{}
					break
				}
				ids = append(ids, index[k][0])
			}
		}
		needs = append(needs, ids)
	}
	return needs
}

func TestBlindScore(t *testing.T) {
	dir, grade := os.Getenv("STORY_DIR"), os.Getenv("STORY_GRADE")
	if dir == "" || grade == "" || os.Getenv("BLIND_RUN") != "1" {
		t.Skip("requires sealed search outputs")
	}
	b := blindCounts{map[string]tally{}, map[string][]tally{}}
	for _, suffix := range []string{"05", "14"} {
		need := blindTargets(dir, grade, suffix)
		rows := sources(dir, "100K-"+suffix)
		a, c := blindMarks(t, "A"+suffix, rows), blindMarks(t, "B"+suffix, rows)
		agree := b.get("agreement/" + suffix)
		for i, r := range a {
			agree["exchanges"]++
			if r.Claim.Role == c[i].Claim.Role {
				agree["role"]++
			}
			for j := 0; j < i; j++ {
				x, y := a[j].Claim.Entity == r.Claim.Entity, c[j].Claim.Entity == c[i].Claim.Entity
				if x {
					agree["A"]++
				}
				if y {
					agree["B"]++
				}
				if x && y {
					agree["both"]++
				}
			}
		}
		var control []result
		for _, who := range []string{"A", "B"} {
			var reads []result
			load(dir, who+suffix+".search", &reads)
			if len(reads) != len(need) {
				t.Fatal("lost reads")
			}
			for i, r := range reads {
				if control != nil && !slices.Equal(control[i].Flat, r.Flat) {
					t.Fatal("seed mismatch across maps")
				}
				panel := "fresh"
				if i >= 8 {
					panel = "replay"
				}
				if len(need[i]) == 0 {
					if i < 8 {
						t.Fatal("empty fresh target")
					}
					if who == "A" {
						k := "unmapped"
						if need[i] == nil {
							k = "abstention"
						}
						b.get("excluded/" + suffix)[k]++
					}
					continue
				}
				b.assess(panel+"/"+who, r, need[i])
				b.assess(panel+"/"+who+suffix, r, need[i])
			}
			control = reads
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
	save(dir, "blind.json", b)
}
