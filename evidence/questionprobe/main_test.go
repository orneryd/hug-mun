package main

import (
	"bytes"
	"encoding/json"
	"reflect"
	"strings"
	"testing"
)

func TestBoundReads(t *testing.T) {
	key := "red bike' OR true"
	d := data{Scope: "demo", Entities: map[string][]float32{key: {1, 0}, "bike": {0, 1}},
		Claims: []claim{
			{Key: key, Source: "a", Kind: "return", Turn: 1, Until: 4, Day: 5},
			{Key: key, Source: "b", Kind: "return", Turn: 4, Day: 2},
			{Key: key, Source: "c", Kind: "return", Turn: 1},
			{Key: "bike", Source: "d", Kind: "return", Turn: 1, Day: 1},
			{Key: key, Source: "e", Kind: "report", Turn: 3, Pos: 6},
			{Key: key, Source: "f", Kind: "report", Turn: 3, Pos: 5},
		}}
	for _, r := range []task{{events, "return", nil, 3, 5}, {events, "return", nil, 4, 5}, {events, "return", nil, 4, 1}, {count, "report", nil, 4, 5}, {reports, "report", nil, 4, 5}} {
		r.Keys = []string{key}
		d.Tasks = append(d.Tasks, r)
	}
	out, err := run(t.Context(), d)
	if err != nil {
		t.Fatal(err)
	}
	if len(out.Hits) != 5 || len(out.Rows) != 5 {
		t.Fatal(out)
	}
	for _, hits := range out.Hits {
		if len(hits) != 2 || hits[0][1] != "rrf_hybrid" {
			t.Fatal(hits)
		}
	}
	for i, want := range [][][]any{
		{{key, "a", int64(5), int64(1), ""}}, {{key, "b", int64(2), int64(4), ""}}, nil, {{int64(1)}}, {{key, "f", int64(3), int64(5), ""}, {key, "e", int64(3), int64(6), ""}},
	} {
		if len(want) != len(out.Rows[i]) || len(want) > 0 && !reflect.DeepEqual(out.Rows[i], want) {
			t.Errorf("read %d got %#v want %#v", i, out.Rows[i], want)
		}
	}
}

func TestReject(t *testing.T) {
	for _, d := range []data{
		{Entities: map[string][]float32{"a": {1}}},
		{Claims: []claim{{Key: "ghost", Source: "x"}}},
		{Entities: map[string][]float32{"a": nil}, Tasks: []task{{Query: reports + "; RETURN 1"}}},
	} {
		if _, err := run(t.Context(), d); err == nil {
			t.Fatal(d)
		}
	}
}

func TestMissingCandidate(t *testing.T) {
	d := data{Scope: "example", Entities: map[string][]float32{"red": {1, 0}, "blue": {0, 1}},
		Claims: []claim{{Key: "red", Kind: "milestone", Day: 2, Turn: 1, Source: "s"}},
		Tasks:  []task{{events, "milestone", []string{"red", "unknown"}, 2, 2}}}
	var input, output bytes.Buffer
	if err := json.NewEncoder(&input).Encode(d); err != nil {
		t.Fatal(err)
	}
	if err := process(&input, &output); err != nil {
		t.Fatal(err)
	}
	var got result
	if err := json.NewDecoder(&output).Decode(&got); err != nil {
		t.Fatal(err)
	}
	if len(got.Rows) != 1 || got.Rows[0] != nil || len(got.Hits) != 2 {
		t.Fatal(got)
	}
	for _, bad := range []string{"{", `{"claims":[{"key":"missing"}]}`} {
		if err := process(strings.NewReader(bad), &output); err == nil {
			t.Fatal(bad)
		}
	}
}
