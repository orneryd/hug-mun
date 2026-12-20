package main

import (
	"reflect"
	"testing"
)

func TestSurviving(t *testing.T) {
	r := request{Reports: []string{"event", "a", "b", "c"}, Groups: map[string][][]string{"event": {{"a", "b"}, {"a", "c"}}, "a": {{}}}}
	got := run(r)
	if len(got["event"]) != 2 || len(got["a"]) != 1 || len(got["b"]) != 0 {
		t.Fatal(got)
	}
	r.Remove = []string{"b"}
	if got = run(r); !reflect.DeepEqual(got["event"], map[string][]string{"g-event-1": {"a", "c"}}) {
		t.Fatal(got)
	}
	r.Remove = []string{"a"}
	if got = run(r); len(got["event"]) != 0 {
		t.Fatal(got)
	}
	r.Remove = []string{"b", "c"}
	if got = run(r); len(got["event"]) != 0 {
		t.Fatal(got)
	}
	r.Remove = nil
	r.Groups["event"] = [][]string{{"a", "a"}}
	if got = run(r); len(got["event"]) != 0 {
		t.Fatal(got)
	}
}
