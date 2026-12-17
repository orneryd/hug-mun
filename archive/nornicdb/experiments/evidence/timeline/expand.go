package timeline

// Expand spends a shared context budget on seed passages first, then on
// additional candidates from the same conversation. Costs must be positive
// and include separators. Unknown or oversized entries are skipped.
// For example, Expand(topTen, vectorHits, characterCosts, 40, 20000).
// Callers perform access checks before ranking and supplying either list.
func Expand(seed, additional []Passage, costs map[string]int, limit, budget int) []Passage {
	if limit <= 0 || budget <= 0 {
		return nil
	}
	seen := make(map[string]bool)
	var out []Passage
	for _, list := range [][]Passage{seed, additional} {
		for _, p := range list {
			cost := costs[p.ID]
			if cost <= 0 || cost > budget || seen[p.ID] {
				continue
			}
			out = append(out, p)
			seen[p.ID] = true
			budget -= cost
			if len(out) == limit || budget == 0 {
				return out
			}
		}
	}
	return out
}
