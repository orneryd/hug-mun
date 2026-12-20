package main

import "testing"

func TestUnguidedHitCannotReplaceAValidatedLink(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	r := request{Query: "bicycle repair", Vector: []float32{1, 0, 0}, Reports: []report{
		{"old", "bicycle repair at the workshop", 1, []float32{1, 0.1, 0}},
		{"extra", "bicycle repair", 2, []float32{1, 0, 0}},
		{"new", "bicycle repair was postponed", 3, []float32{1, 0.2, 0}},
	}, Cut: 3, Links: [][2]string{{"new", "old"}}}
	got := run(r)
	if got.Checked != 2 || len(got.Joint) < 2 || got.Joint[0] != "new" || got.Joint[1] != "old" || len(got.Recent) != 0 {
		t.Fatalf("%+v", got)
	}
	r.Links = nil
	if miss := run(r); miss.Checked != 0 || len(miss.Joint) != 0 || len(miss.Flat) != 3 {
		t.Fatalf("%+v", miss)
	}
}
