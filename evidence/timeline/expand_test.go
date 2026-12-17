package timeline

import (
	"testing"

	"github.com/stretchr/testify/require"
)

func TestExpand(t *testing.T) {
	a, b, c, d := Passage{"first", 1, true}, Passage{"repeat", 2, false}, Passage{"outside", 3, false}, Passage{"tail", 4, false}
	seed := []Passage{a, b}
	more := []Passage{b, c, d, a}
	costs := map[string]int{"first": 4, "repeat": 9, "tail": 2}
	for _, tc := range []struct {
		name          string
		limit, budget int
		want          []Passage
	}{
		{"exact fit", 3, 15, []Passage{a, b, d}},
		{"skip large and missing", 3, 6, []Passage{a, d}},
		{"keep prefix", 1, 20, []Passage{a}},
		{"empty budget", 3, 0, nil},
		{"empty limit", 0, 10, nil},
		{"nothing fits", 5, 1, nil},
	} {
		t.Run(tc.name, func(t *testing.T) {
			require.Equal(t, tc.want, Expand(seed, more, costs, tc.limit, tc.budget))
		})
	}
	require.Equal(t, []Passage{a, b}, seed)
	require.Equal(t, []Passage{b, c, d, a}, more)
	require.Equal(t, []Passage{d}, Expand(nil, more, map[string]int{"repeat": 0, "outside": -9, "tail": 1}, 3, 2))
}
