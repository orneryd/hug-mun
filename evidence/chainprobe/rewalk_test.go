package main

import (
	"bytes"
	"encoding/json"
	"reflect"
	"testing"
)

func TestRewalk(t *testing.T) {
	c := sample()
	c.Messages = c.Messages[:4]
	c.Reports, c.Changes = c.Changes[:4], nil
	c.Rewalk = true
	c.Entities = []entity{{ID: "bike"}, {ID: "lamp"}}
	for i, n := range []int64{1, 2, 4, 3} {
		c.Reports[i].Recorded = n
		c.Messages[i].Events[0].Occurred = "bike"
	}
	c.Messages[0].Events[1].Occurred = "lamp"
	var in, out bytes.Buffer
	call := func() error {
		in.Reset()
		out.Reset()
		if err := json.NewEncoder(&in).Encode(c); err != nil {
			t.Fatal(err)
		}
		return run(t.Context(), &in, &out)
	}
	if err := call(); err != nil {
		t.Fatal(err)
	}
	var rows []selection
	if err := json.Unmarshal(out.Bytes(), &rows); err != nil {
		t.Fatal(err)
	}
	if len(rows) != 1 || len(rows[0].Hybrid) != 0 || !reflect.DeepEqual(rows[0].Paths, map[string]map[string][]string{"bike": {"report": {"e4.0", "e3.0", "e2.0", "e1.0"}, "status": {"e2.0", "e4.0", "e1.0"}}, "lamp": {"report": {"e1.7"}}}) {
		t.Fatal(out.String())
	}
	c.Queries = []lookup{{Text: "bad"}}
	if call() == nil {
		t.Fatal("mixed search and rewalk")
	}
	c.Queries = nil
	c.Reports[0].Subject = "lamp"
	if call() == nil {
		t.Fatal("cross-entity claim")
	}
}
