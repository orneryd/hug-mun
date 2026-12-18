package main

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func TestReportClock(t *testing.T) {
	c := sample()
	c.Reports, c.Changes = c.Changes[:4], nil
	for i, turn := range []int64{1, 2, 4, 3} {
		c.Reports[i].Recorded = turn
		c.Reports[i].Since += 730000
	}
	send := func(c corpus) (string, error) {
		var in, out bytes.Buffer
		enc := json.NewEncoder(&in)
		enc.Encode(c)
		for _, known := range []int64{2, 3, 4} {
			enc.Encode(readTime{"bike", "status", 730005, known})
		}
		err := run(t.Context(), &in, &out)
		return out.String(), err
	}
	got, err := send(c)
	if err != nil {
		t.Fatal(err)
	}
	for _, s := range []string{`["PRECEDES","one","three"]`, `["PRECEDES","three","two"]`, `["SUPERSEDES","four","three"]`, "\n[[730001,\"broken\",\"v/one\",\"broken\"]]\n[[730004,\"fixed\",\"v/three\",\"fixed\"]]\n[[730004,\"under repair\",\"v/four\",\"under repair\"]]"} {
		if !strings.Contains(got, s) {
			t.Fatal(got)
		}
	}
	for _, edit := range []func(*corpus){
		func(b *corpus) { b.Changes = b.Reports },
		func(b *corpus) { b.Changes, b.Reports = b.Reports, nil },
		func(b *corpus) { b.Reports[1].Recorded++ },
		func(b *corpus) { b.Reports[1].Recorded = -1 },
		func(b *corpus) { b.Reports[2].Revises = "one" },
		func(b *corpus) { b.Reports[2].Revises = "" },
	} {
		b := c
		b.Reports = append([]change(nil), c.Reports...)
		edit(&b)
		if out, err := send(b); err == nil || out != "" {
			t.Fatal(out, err)
		}
	}
}
