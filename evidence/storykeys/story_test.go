//go:build storykeys

package storykeys

import "testing"

// A link is an attributed annotation. Include its evidence without counting
// that evidence as another match or declaring either description true.
type story struct {
	Scope, Revision, Topic string
	Cutoff                 int64
	Coverage, Finding      string
	Matches, Support       []report
}

func describe(q query, revision string, matches, visible []report) story {
	v := story{q.Scope, revision, q.Entity, q.Cutoff, "complete_marked_prefix", "reports", append([]report{}, matches...), []report{}}
	if len(matches) == 0 {
		v.Finding = "unknown"
		return v
	}
	byID := map[string]report{}
	for _, r := range visible {
		byID[r.Claim.ID] = r
	}
	seen := map[string]bool{}
	for _, r := range matches {
		seen[r.Claim.ID] = true
	}
	for _, r := range matches {
		for {
			m := r.Claim
			if m.Link == "conflicts" {
				v.Finding = "conflicting_reports"
			}
			if v.Finding == "reports" && (m.Link == "possible_same" || m.Link == "possible_move" || m.Link == "possible_same_order" || m.Role == "uncertain") {
				v.Finding = "unresolved"
			}
			if m.Target == "" || seen[m.Target] {
				break
			}
			prior, ok := byID[m.Target]
			if !ok || prior.Passage.Tick > q.Cutoff || prior.Claim.Entity != q.Entity {
				panic("reference outside verified stream")
			}
			v.Support = append(v.Support, prior)
			seen[m.Target] = true
			r = prior
		}
	}
	return v
}
func TestPresentation(t *testing.T) {
	q := query{Entity: "store", Cutoff: 4}
	a := report{Claim: mark{Entity: "store", ID: "a"}}
	b := report{Claim: mark{Entity: "store", ID: "b", Link: "possible_move", Target: "a"}}
	v := describe(q, "frozen", []report{b}, []report{a, b})
	if len(v.Support) != 1 || v.Support[0].Claim.ID != "a" || v.Finding != "unresolved" || len(v.Matches) != 1 {
		t.Fatal(v)
	}
	if describe(q, "frozen", nil, []report{a}).Finding != "unknown" {
		t.Fatal("claimed absence")
	}
	b.Claim.Link = "conflicts"
	if describe(q, "frozen", []report{a, b}, []report{a, b}).Finding != "conflicting_reports" {
		t.Fatal("lost conflict")
	}
}
