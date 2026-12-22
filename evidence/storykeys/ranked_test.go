//go:build storykeys

package storykeys

import (
	"os"
	"slices"
	"testing"
)

const rankStudy = "../../notes/ai-generated/ranked-chains"

func rankRun() bool { return os.Getenv("RANK_CHAINS") == "1" }

// Each child has one sealed, receipt-ordered chain. A phrase elects its
// highest-ranked member even when already delivered. No backfilling.
func rankWithin(base []any, chains, phrases [][]any) (chosen, ends []any) {
	chosen, ends = slices.Clone(base), slices.Clone(base)
	seen := map[any]bool{}
	for _, chain := range chains {
		if len(chain) == 0 {
			panic("empty activity")
		}
		members := map[any]bool{}
		for _, id := range chain {
			if seen[id] {
				panic("duplicate activity membership")
			}
			seen[id], members[id] = true, true
		}
		before := len(chosen)
		for _, order := range phrases {
			pos := slices.IndexFunc(order, func(k any) bool { return members[k] })
			if pos < 0 {
				panic("missing child in complete ranking")
			}
			chosen = add(chosen, order[pos])
		}
		// The positional control uses the same number of *new* body pairs per child.
		for i := 0; len(ends) < len(chosen); i++ {
			if i >= len(chain) {
				panic("unmatched chain volume")
			}
			j := i / 2
			if i%2 != 0 {
				j = len(chain) - 1 - j
			}
			ends = add(ends, chain[j])
		}
		if len(chosen)-before > len(phrases) {
			panic("excess phrase winners")
		}
	}
	return
}

func (g *graph) rankChains(r *treeRead, q dialQuery, chains [][]any, split, dials []any, total, stride int, fetch func([]any) []string) {
	base := slices.Clone(split)
	for _, id := range dials {
		base = add(base, id)
	}
	var order [][]any
	for _, part := range append([]string{q.Question}, q.Parts...) {
		list := ranked(g.retrieve(part, "", int64(total)))
		if len(list) != total {
			panic("incomplete RRF permutation")
		}
		order = append(order, list)
	}
	chosen, ends := rankWithin(base, chains, order[1:])
	deep := roundRobin(split, order, len(chosen))
	b := r.Bodies
	b["protected"] = fetch(base)
	for _, arm := range []struct {
		name string
		keys []any
	}{{"ranked", chosen}, {"position", ends}, {"deeper", deep}} {
		ids := fetch(arm.keys)
		if len(ids) != stride*len(chosen) {
			panic("unequal body counts")
		}
		for _, k := range b["splitMatched"] {
			if !slices.Contains(ids, k) {
				panic("split displacement")
			}
		}
		if arm.name != "deeper" {
			for _, k := range b["protected"] {
				if !slices.Contains(ids, k) {
					panic("lost protected result")
				}
			}
			for _, k := range ids {
				if !slices.Contains(b["protected"], k) && !slices.Contains(b["multiAll"], k) {
					panic("unverified addition")
				}
			}
		}
		b[arm.name] = ids
	}
}

func TestTreeRanked(t *testing.T) {
	base := []any{"protected", "a"}
	chains := [][]any{{"a", "b", "middle", "c", "d"}, {"x", "y", "z"}}
	orders := [][]any{{"middle", "b", "x", "z"}, {"a", "y", "b"}, {"middle", "z"}}
	got, ends := rankWithin(base, chains, orders)
	if !slices.Equal(got, []any{"protected", "a", "middle", "x", "y", "z"}) || !slices.Equal(ends, []any{"protected", "a", "d", "x", "z", "y"}) {
		t.Fatal(got, ends)
	}
	got, ends = rankWithin(base, nil, orders)
	if !slices.Equal(got, base) || !slices.Equal(ends, base) {
		t.Fatal("expanded without scope")
	}
	for _, bad := range [][][]any{{{}}, {{"outside"}}, {{"a", "middle"}, {"a", "middle"}}} {
		func() {
			defer func() {
				if recover() == nil {
					t.Fatal("accepted invalid chain", bad)
				}
			}()
			rankWithin(base, bad, orders)
		}()
	}
}
