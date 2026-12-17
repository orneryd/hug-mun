// Package timeline selects evidence for conversational interval questions.
// The application supplies scoped candidates and identifies explicit dates.
// It does not infer that the oldest passage describes the earliest event.
package timeline

// Passage describes where evidence occurred in the conversation.
type Passage struct {
	ID       string
	Position int
	Dated    bool
}

// Rank interleaves keyword results with a second ranking of the whole question.
// When both endpoint searches are supplied it reserves space for up to two
// dated passages per endpoint, including the earliest mention in the shortlist.
// Only provide candidates from a single conversation with consistent immutable
// IDs and positions. For example, Rank(words, reranked, start, end, 10).
func Rank(words, reranked, start, end []Passage, limit int) []Passage {
	if limit <= 0 {
		return nil
	}
	base := alternate(words, reranked, limit)
	if len(start) == 0 || len(end) == 0 {
		return base
	}
	pair := alternate(dates(start), dates(end), 4)
	// Compare the direct retrieval and a list with the two endpoints first.
	// A duplicate uses only one slot even when both endpoints rank it highly.
	front := append(pair, base...)
	early := alternate(front, nil, limit)
	pool := alternate(base, early, 2*limit)
	anchor := -1
	for i, p := range pool {
		if p.Dated && (anchor < 0 || p.Position < pool[anchor].Position) {
			anchor = i
		}
	}
	if anchor > 0 {
		first := pool[anchor]
		copy(pool[1:anchor+1], pool[:anchor])
		pool[0] = first
	}
	return pool[:min(limit, len(pool))]
}
func dates(hits []Passage) []Passage {
	var out []Passage
	for _, p := range hits {
		if p.Dated {
			out = append(out, p)
		}
		if len(out) == 2 {
			break
		}
	}
	return out
}
func alternate(left, right []Passage, limit int) []Passage {
	seen := map[string]bool{}
	var out []Passage
	for i := 0; i < max(len(left), len(right)); i++ {
		for _, list := range [][]Passage{left, right} {
			if i >= len(list) || seen[list[i].ID] {
				continue
			}
			p := list[i]
			seen[p.ID] = true
			out = append(out, p)
			if len(out) == limit {
				return out
			}
		}
	}
	return out
}
