package main

import (
	"testing"
)

func TestMaterializationChangesRankOnly(t *testing.T) {
	rows, err := probe(t.Context())
	if err != nil {
		t.Fatal(err)
	}
	want := []sample{
		{"cold", 0, 0, "", .5, .5, true},
		{"scalar", 1, 0, "", .5, .5, true},
		{"one", 1, 1, "", .5, .5, true},
		{"two", 1, 2, "", .5, .5, true},
		{"threshold", 1, 3, "review_tier", .5, .75, true},
		{"repeated", 97, 100, "review_tier", .5, .75, true},
	}
	if len(rows) != len(want) {
		t.Fatal(rows)
	}
	for i, v := range want {
		if rows[i] != v {
			t.Fatalf("step %d: got %+v, want %+v", i, rows[i], v)
		}
	}
}
