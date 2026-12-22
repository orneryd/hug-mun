//go:build storykeys

package storykeys

import (
	"slices"
	"testing"
)

func (g *graph) pick(seeds []any) string {
	votes := g.run(parentVotes, props{"keys": seeds})
	for _, r := range votes {
		if !slices.Contains(seeds, r[1]) {
			panic("vote outside seeds")
		}
	}
	return dominant(votes)
}

// Separate plural scopes from per-phrase votes. Keep the protected single
// choice even when every individual phrase abstains.
func (r treeRead) selection() []string {
	var out []string
	for _, p := range append([]string{r.Selected}, r.Votes...) {
		if p != "" && !slices.Contains(out, p) {
			out = append(out, p)
		}
	}
	return out
}

func (g *graph) extend(r *treeRead, q dialQuery, parents map[string]string, seeds, boundary, all []any, fetch func([]any) []string, stride int, chains *[][]any) {
	if len(q.Parts) < 1 || len(q.Parts) > 3 {
		panic("bad decomposition")
	}
	for _, part := range q.Parts {
		ks := ranked(g.retrieve(part, "", 6))
		if len(ks) != 6 {
			panic("incomplete phrase retrieval")
		}
		r.Votes = append(r.Votes, g.pick(ks))
	}
	for _, p := range r.selection() {
		if p == r.Selected {
			continue
		}
		edges, chain, _ := g.collectParent(p, nil, parents, chains)
		for _, k := range edges {
			boundary = add(boundary, k)
		}
		for _, k := range chain {
			all = add(all, k)
		}
	}
	out := r.Bodies
	out["multi"], out["multiAll"] = fetch(boundary), fetch(all)
	out["wholeMatched"], out["splitMatched"] = g.volumeControls(q, seeds, len(boundary), fetch)
	for _, k := range []string{"multi", "wholeMatched", "splitMatched"} {
		if len(out[k]) != len(boundary)*stride {
			panic("multi volume mismatch")
		}
	}
	if len(out["multiAll"]) != len(all)*stride {
		panic("incomplete chain delivery")
	}
}

func TestTreeIndependent(t *testing.T) {
	a, b := []any{"one", "ra"}, []any{"one", "rb"}
	c, d := []any{"two", "rc"}, []any{"two", "rd"}
	v := treeRead{Votes: []string{dominant([][]any{a}), dominant([][]any{b}), dominant([][]any{a, b, c, d})}}
	if len(v.selection()) != 0 {
		t.Fatal("weak or tied votes pooled")
	}
	v.Selected = "base"
	v.Votes = []string{dominant([][]any{a, b, c}), dominant([][]any{c, d, a}), dominant([][]any{c, d})}
	if !slices.Equal(v.selection(), []string{"base", "one", "two"}) {
		t.Fatal("lost selection or duplicated scope")
	}
}

func (r treeRead) auditMulti(m tally, need []string, owner map[string]string) {
	scopes := r.selection()
	m["votes"] += len(r.Votes)
	for _, p := range r.Votes {
		if p == "" {
			m["noWinner"]++
		}
	}
	if len(scopes) > 1 {
		m["plural"]++
	}
	if len(scopes) == 0 {
		m["unbound"]++
	}
	if len(scopes) > 0 && (len(scopes) > 1 || r.Selected == "") {
		m["expanded"]++
	}
	for _, pair := range [][2]string{{"tree", "multi"}, {"all", "multiAll"}, {"multi", "multiAll"}} {
		for _, id := range r.Bodies[pair[0]] {
			if !slices.Contains(r.Bodies[pair[1]], id) {
				panic("lost evidence")
			}
		}
	}
	for _, id := range r.Bodies["multiAll"] {
		if !slices.Contains(r.Bodies["dials"], id) && !slices.Contains(scopes, owner[id]) {
			panic("foreign parent")
		}
	}
	if len(need) == 0 {
		return
	}
	for _, p := range scopes {
		if !slices.ContainsFunc(need, func(k string) bool { return owner[k] == p }) {
			m["noCitationInScope"]++
		}
		m["selected"]++
	}
	for _, id := range need {
		if slices.Contains(r.Bodies["multi"], id) {
			continue
		}
		switch {
		case owner[id] == "-":
			m["multiMissingOwner"]++
		case !slices.Contains(scopes, owner[id]):
			m["multiMissOutside"]++
		case !slices.Contains(r.Bodies["multiAll"], id):
			panic("missing in full selected stream")
		default:
			m["multiMissInterior"]++
		}
	}
}
