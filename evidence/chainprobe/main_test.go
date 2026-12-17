package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"reflect"
	"strings"
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

func sample() corpus {
	c := corpus{Scope: "member"}
	for i, s := range []string{"broken", "fixed later", "fixed", "under repair", "used", "green"} {
		c.Messages = append(c.Messages, message{Turn: i + 1, Events: []mention{{Offset: 0, Stop: len(s), Quote: s, Topic: "bike"}}})
	}
	c.Messages[0].Events = append(c.Messages[0].Events, mention{Offset: 7, Stop: 8, Quote: "雪"})
	c.Changes = []change{
		{ID: "one", Source: "e1.0", Subject: "bike", Field: "status", Value: "broken", Since: 1, Recorded: 1},
		{ID: "two", Source: "e2.0", Subject: "bike", Field: "status", Value: "fixed", Since: 7, Recorded: 7},
		{ID: "four", Source: "e4.0", Subject: "bike", Field: "status", Value: "under repair", Since: 4, Recorded: 9, Revises: "three"},
		{ID: "three", Source: "e3.0", Subject: "bike", Field: "status", Value: "fixed", Since: 4, Recorded: 8},
		{ID: "five", Source: "e5.0", Subject: "bike", Field: "usage", Value: "used", Since: 1, Recorded: 5},
		{ID: "six", Source: "e6.0", Subject: "lamp", Field: "status", Value: "green", Since: 1, Recorded: 6},
	}
	return c
}

func TestHistoryAndProvenance(t *testing.T) {
	c := sample()
	ctx := t.Context()
	mem := storage.NewMemoryEngine()
	defer mem.Close()
	g, err := ingest(ctx, storage.NewNamespacedEngine(mem, "chain"), c)
	if err != nil {
		t.Fatal(err)
	}
	h, err := g.trusted(ctx, c.Changes)
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		q    readTime
		want string
	}{
		{readTime{"bike", "status", 0, 10}, "[]"},
		{readTime{"bike", "status", 5, 7}, `[[1,"broken","v/one","broken"]]`},
		{readTime{"bike", "status", 5, 8}, `[[4,"fixed","v/three","fixed"]]`},
		{readTime{"bike", "status", 4, 9}, `[[4,"under repair","v/four","under repair"]]`},
		{readTime{"bike", "status", 7, 10}, `[[7,"fixed","v/two","fixed later"]]`},
		{readTime{"bike", "usage", 7, 10}, `[[1,"used","v/five","used"]]`},
		{readTime{"lamp", "status", 7, 10}, `[[1,"green","v/six","green"]]`},
	} {
		rows, err := h.at(ctx, tc.q)
		if err != nil {
			t.Fatal(err)
		}
		if rows == nil {
			rows = [][]any{}
		}
		b, err := json.Marshal(rows)
		if err != nil || string(b) != tc.want {
			t.Fatalf("%+v got %s want %s", tc.q, b, tc.want)
		}
	}
	if _, err := h.at(ctx, readTime{}); err == nil {
		t.Fatal("empty request")
	}
	for _, tc := range []struct{ query, want string }{
		{"MATCH (a:Slot)-[:PRECEDES]->(b:Slot) RETURN a.since,b.since ORDER BY a.since", `[[1,4],[4,7]]`},
		{"MATCH (a:Claim)-[:SUPERSEDES]->(b:Claim) RETURN a.key,b.key", `[["v/four","v/three"]]`},
		{"MATCH (a:Message)-[:NEXT_REPORT]->(b:Message) RETURN a.turn,b.turn ORDER BY a.turn", `[[1,2],[2,3],[3,4],[4,5],[5,6]]`},
		{"MATCH (e:Observation)-[:SUPPORTED_BY]->(a:Clause)-[:NEXT]->(b:Clause)-[:PART_OF]->(m:Message) RETURN e.key,b.quote,m.turn", `[["e1.0","雪",1]]`},
	} {
		r, err := h.exec.Execute(ctx, tc.query, nil)
		if err != nil {
			t.Fatal(err)
		}
		got, err := json.Marshal(r.Rows)
		if err != nil || string(got) != tc.want {
			t.Fatalf("%s: %s", tc.query, got)
		}
	}
	for _, stmt := range []string{
		"CREATE (:Slot {key:'bad',scope:'member',subject:'bike',field:'status',since:2,until:5})",
		"CREATE (:Claim {key:'badclaim',slot:'s/three',recorded:8,retired:11})",
	} {
		if _, err := h.exec.Execute(ctx, stmt, nil); err == nil {
			t.Fatalf("accepted overlapping interval: %s", stmt)
		}
	}
	row, err := g.read(ctx, "e1.0")
	if err != nil || row.Next != "e1.7" || row.Later != "e2.0" || row.Quote != "broken" {
		t.Fatal(row, err)
	}
	row, err = g.read(ctx, "e1.7")
	if err != nil || row.Previous != "e1.0" || row.Next != "" || row.Earlier != "" {
		t.Fatal(row, err)
	}
	row, err = g.read(ctx, "e2.0")
	if err != nil || row.Earlier != "e1.0" || row.Previous != "" {
		t.Fatal(row, err)
	}
	for _, id := range []string{"", "c1.0", "e9.5"} {
		if _, err := g.read(ctx, id); err == nil {
			t.Fatal(id)
		}
	}
	// Corrupt an otherwise valid chain to exercise the read guard.
	if err := g.store.CreateEdge(ctx, &storage.Edge{ID: "bad", StartNode: "e1.0", EndNode: "e4.0", Type: "NEXT_MENTION"}); err != nil {
		t.Fatal(err)
	}
	if _, err := g.read(ctx, "e1.0"); err == nil {
		t.Fatal("fork accepted")
	}
}

func TestRejectAmbiguity(t *testing.T) {
	for n, edit := range []func(*corpus){
		func(c *corpus) { c.Scope = "" },
		func(c *corpus) { c.Messages[1].Turn = 1 },
		func(c *corpus) { c.Messages[0].Events[1].Offset = 4 },
		func(c *corpus) { c.Messages[0].Events[0].Stop = 5 },
		func(c *corpus) { c.Changes[0].Source = "e42.0" },
		func(c *corpus) { c.Changes[0].ID = "" },
		func(c *corpus) { c.Changes[0].Recorded = 0 },
		func(c *corpus) { c.Changes[1].ID = "one" },
		func(c *corpus) { c.Changes[2].Revises = "one" },
		func(c *corpus) { c.Changes[2].Revises = "" },
		func(c *corpus) { c.Changes[2].Recorded = 8 },
		func(c *corpus) { c.Changes[2].Subject = "lamp" },
		func(c *corpus) { v := c.Changes[2]; v.ID = "stale"; v.Recorded = 10; c.Changes = append(c.Changes, v) },
	} {
		c := sample()
		edit(&c)
		in, err := json.Marshal(c)
		if err != nil {
			t.Fatal(err)
		}
		var out bytes.Buffer
		if err := run(t.Context(), bytes.NewReader(in), &out); err == nil || out.Len() != 0 {
			t.Fatal(n, err, out.String())
		}
	}
}
func TestSession(t *testing.T) {
	input, _ := json.Marshal(sample())
	var b bytes.Buffer
	err := run(t.Context(), strings.NewReader(fmt.Sprintf("%s\n%s\n%s\n", input, `["e2.0"]`, `{"Subject":"bike","Field":"status","Day":7,"Known":10}`)), &b)
	if err != nil {
		t.Fatal(err)
	}
	dec := json.NewDecoder(&b)
	var counts map[string]int
	var result map[string]row
	var final [][]any
	if dec.Decode(&counts) != nil || counts["PRECEDES"] != 2 || counts["SUPERSEDES"] != 1 || dec.Decode(&result) != nil || result["e2.0"].Earlier != "e1.0" || dec.Decode(&final) != nil || !reflect.DeepEqual(final, [][]any{{float64(7), "fixed", "v/two", "fixed later"}}) {
		t.Fatal(counts, result, final)
	}
}

func TestInvalidRequests(t *testing.T) {
	c := sample()
	data, _ := json.Marshal(c)
	c.Changes = nil
	plain, _ := json.Marshal(c)
	for _, input := range []string{"", "{", "{\"extra\":1}", string(plain) + " {}", string(plain) + " [", string(plain) + " null", string(plain) + " 0", string(plain) + ` ["e1.0","e333.0"]`, string(data) + ` {"subject":"bike","field":"status","day":1}`, string(data) + ` {"subject":"bike","field":"status","day":1,"known":2,"untill":4}`} {
		var out bytes.Buffer
		if run(t.Context(), strings.NewReader(input), &out) == nil || bytes.Count(out.Bytes(), []byte("\n")) > 1 {
			t.Fatalf("unexpected reply %q", out.String())
		}
	}
}

func TestAcrossBatches(t *testing.T) {
	c := corpus{Scope: "batch"}
	for i := 1; i <= 512; i++ {
		c.Messages = append(c.Messages, message{Turn: i, Events: []mention{{Quote: "語", Stop: 1, Topic: "shared"}}})
	}
	input, err := json.Marshal(c)
	if err != nil {
		t.Fatal(err)
	}
	var b bytes.Buffer
	if err := run(t.Context(), strings.NewReader(string(input)+` ["e342.0","e343.0"]`), &b); err != nil {
		t.Fatal(err)
	}
	d := json.NewDecoder(&b)
	var counts map[string]int
	var rows map[string]row
	if d.Decode(&counts) != nil || counts["NEXT_REPORT"] != 511 || counts["NEXT_MENTION"] != 511 || counts["NEXT"] != 0 || d.Decode(&rows) != nil || rows["e342.0"].Later != "e343.0" || rows["e343.0"].Earlier != "e342.0" {
		t.Fatal(counts, rows)
	}
}

func TestRequireBothTimes(t *testing.T) {
	c := sample()
	c.Changes = c.Changes[:1]
	c.Changes[0].Since = 0
	c.Changes[0].Recorded = 0
	data, err := json.Marshal(c)
	if err != nil {
		t.Fatal(err)
	}
	var good bytes.Buffer
	if err := run(t.Context(), bytes.NewReader(data), &good); err != nil {
		t.Fatalf("explicit epoch zero: %v", err)
	}
	for _, field := range []string{"Since", "Recorded"} {
		for _, replacement := range []string{"", `,"` + field + `":null`} {
			input := strings.Replace(string(data), `,"`+field+`":0`, replacement, 1)
			var out bytes.Buffer
			if err := run(t.Context(), strings.NewReader(input), &out); err == nil || out.Len() != 0 {
				t.Errorf("accepted missing %s", field)
			}
		}
	}
}
