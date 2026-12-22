//go:build storykeys

package storykeys

import (
	"fmt"
	"os"
	"slices"
	"strings"
	"testing"
)

type tally map[string]int

func (m tally) measure(got, need []string, ordered bool) {
	m["cases"]++
	m["returned"] += len(got)
	m["required"] += len(need)
	for _, v := range need {
		if !slices.Contains(got, v) {
			m["missing"]++
		} else {
			m["hits"]++
		}
	}
	for _, v := range got {
		if !slices.Contains(need, v) {
			m["extra"]++
		}
	}
	if complete(got, need) {
		m["all"]++
	}
	if len(got) == len(need) && complete(got, need) {
		if ordered && !slices.Equal(got, need) {
			m["orderOnly"]++
		} else {
			m["exact"]++
		}
	}
}
func complete(got, need []string) bool {
	for _, v := range need {
		if !slices.Contains(got, v) {
			return false
		}
	}
	return true
}
func flatten(v any, seen map[string]bool) bool {
	switch a := v.(type) {
	case nil:
		return false
	case []any:
		if len(a) == 0 {
			return false
		}
		for _, x := range a {
			if !flatten(x, seen) {
				return false
			}
		}
	case map[string]any:
		if len(a) == 0 {
			return false
		}
		for _, x := range a {
			if !flatten(x, seen) {
				return false
			}
		}
	default:
		seen[fmt.Sprint(v)] = true
	}
	return true
}
func TestScore(t *testing.T) {
	dir, grade := os.Getenv("STORY_DIR"), os.Getenv("STORY_GRADE")
	if dir == "" || grade == "" {
		t.Skip("scoring only after capture")
	}
	expected := map[string][]string{}
	for _, v := range table("expected", 2) {
		if _, ok := expected[v[0]]; ok {
			t.Fatal("duplicate case")
		}
		if v[1] == "-" {
			expected[v[0]] = nil
		} else {
			expected[v[0]] = strings.Fields(v[1])
		}
	}
	out := map[string]tally{}
	get := func(k string) tally {
		if out[k] == nil {
			out[k] = tally{}
		}
		return out[k]
	}
	for _, name := range []string{"100K-03", "100K-15", "fiction"} {
		panel := "BEAM"
		if name == "fiction" {
			panel = "fiction"
		}
		var responses map[string]map[string][]string
		load(dir, name+".answers", &responses)
		for _, q := range requests(name) {
			need, ok := expected[q.Name]
			if !ok {
				t.Fatal(q.Name)
			}
			delete(expected, q.Name)
			v := responses[q.Name]
			if len(v) != 8 {
				t.Fatal("bad arm count")
			}
			for arm, got := range v {
				for _, k := range []string{"all", panel} {
					get(k+"/"+arm).measure(got, need, true)
				}
				if (arm == "none" || arm == "cursor") && !slices.Equal(got, need) {
					t.Errorf("mismatch %s %s %v vs %v", q.Name, arm, got, need)
				}
			}
		}
		var reads []result
		load(dir, name+".search", &reads)
		var need [][]string
		if name == "fiction" {
			need = [][]string{{"r01", "r03", "r05", "r13"}, {"r07", "r08", "r09", "r19"}, {"r14"}}
		} else {
			var gold struct {
				Turns     [][3]string
				Questions [][3]any
			}
			load(grade, name+".json", &gold)
			var qs []string
			load(dir, name+".questions", &qs)
			sources := sources(dir, name)
			if len(gold.Turns) != len(sources) || len(gold.Questions) != 20 {
				t.Fatal(name)
			}
			index := map[string][]string{}
			for i, r := range gold.Turns {
				if r[1] != sources[i].Key || r[2] != sources[i].SHA256 {
					t.Fatal("source bytes")
				}
				index[r[0]] = append(index[r[0]], r[1])
			}
			for i, q := range gold.Questions {
				if q[1] != qs[i] {
					t.Fatal("question changed")
				}
				seen := map[string]bool{}
				var targets []string
				if q[0] == "abstention" {
					get("BEAM/search")["abstention"]++
				} else {
					if flatten(q[2], seen) {
						for id := range seen {
							if len(index[id]) != 1 {
								targets = nil
								break
							}
							targets = append(targets, index[id][0])
						}
					}
					if len(targets) == 0 {
						get("BEAM/search")["unmapped"]++
					}
				}
				need = append(need, targets)
			}
		}
		if len(need) != len(reads) {
			t.Fatal("missing reads")
		}
		var annotated []report
		load(dir, name+".admitted", &annotated)
		marked := map[string]bool{}
		rows := sources(dir, name)
		for _, r := range annotated {
			marked[r.Claim.Source] = true
		}
		for j := 1; j < len(rows); j++ {
			if rows[j].Speaker == "assistant" && rows[j-1].Speaker == "user" && marked[rows[j-1].Key] {
				marked[rows[j].Key] = true
			}
		}
		for i, r := range reads {
			n := need[i]
			m := get(panel + "/search")
			m["questions"]++
			m["walks"] += r.Walks
			m["emptyWalks"] += r.Empty
			m["streams"] += r.Streams
			if r.Streams == 0 {
				m["unbound"]++
			}
			if len(r.Equal) != len(r.Sealed) {
				m["unequal"]++
			}
			if len(n) == 0 {
				continue
			}
			eligible := true
			for _, id := range n {
				if !marked[id] {
					eligible = false
					m["unmarked"]++
					if !slices.Contains(r.Sealed, id) {
						m["missUnmarked"]++
					}
				} else if !slices.Contains(r.Sealed, id) {
					m["missMarked"]++
				}
			}
			if eligible {
				m["allMarked"]++
			}
			if complete(r.Sealed, n) && !complete(r.Equal, n) {
				m["win"]++
			}
			if !complete(r.Sealed, n) && complete(r.Equal, n) {
				m["loss"]++
			}
			for arm, got := range map[string][]string{"flat": r.Flat, "guided": r.Guided, "direct": r.Direct, "sealed": r.Sealed, "equal": r.Equal} {
				get(panel+"/search/"+arm).measure(got, n, false)
			}
		}
	}
	if len(expected) != 0 {
		t.Fatal(expected)
	}
	save(dir, "scores.json", out)
}

func TestSourceIDs(t *testing.T) {
	grade, dir := os.Getenv("STORY_GRADE"), os.Getenv("STORY_DIR")
	if grade == "" || dir == "" {
		t.Skip("scoring only")
	}
	var manifest map[string]string
	load(study, "manifest.json", &manifest)
	m := tally{}
	for name := range manifest {
		if name == "fiction" {
			continue
		}
		var gold struct {
			Turns     [][3]string
			Questions [][3]any
		}
		load(grade, name+".json", &gold)
		hits := map[string]int{}
		for _, v := range gold.Turns {
			hits[v[0]]++
		}
		for _, q := range gold.Questions {
			m["questions"]++
			if q[0] == "abstention" {
				m["abstain"]++
				continue
			}
			seen := map[string]bool{}
			if !flatten(q[2], seen) {
				m["unusable"]++
				continue
			}
			missing, many := false, false
			for id := range seen {
				if hits[id] == 0 {
					missing = true
				}
				if hits[id] > 1 {
					many = true
				}
			}
			switch {
			case missing && many:
				m["both"]++
			case missing:
				m["missing"]++
			case many:
				m["multiple"]++
			default:
				m["unique"]++
			}
		}
	}
	if m["questions"] != 2000 {
		t.Fatal(m)
	}
	save(dir, "labels.json", m)
}
