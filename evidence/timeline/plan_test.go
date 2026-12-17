package timeline

import (
	"github.com/stretchr/testify/require"
	"testing"
)

func TestRank(t *testing.T) {
	a, b, c, d, e := Passage{"text", 1, false}, Passage{"middle", 4, true}, Passage{"finish", 6, true}, Passage{"first", 2, true}, Passage{"other", 9, true}
	words, reranked := []Passage{a, b, c}, []Passage{b, a, e}
	for _, tc := range []struct {
		name       string
		start, end []Passage
		limit      int
		want       []Passage
	}{
		{"zero", nil, nil, 0, nil},
		{"one endpoint", []Passage{d}, nil, 3, []Passage{a, b, c}},
		{"overlap", []Passage{a, d, b, e}, []Passage{c, b}, 3, []Passage{d, a, b}},
		{"single slot", []Passage{d}, []Passage{c}, 1, []Passage{d}},
		{"no dates", []Passage{a}, []Passage{a}, 4, []Passage{b, a, c, e}},
		{"exhausted", nil, nil, 99, []Passage{a, b, c, e}},
	} {
		t.Run(tc.name, func(t *testing.T) { require.Equal(t, tc.want, Rank(words, reranked, tc.start, tc.end, tc.limit)) })
	}
	require.Equal(t, []Passage{a, b, c}, words)
	require.Equal(t, []Passage{b, a, e}, reranked)
	require.Empty(t, Rank(nil, nil, nil, nil, 1))
}
