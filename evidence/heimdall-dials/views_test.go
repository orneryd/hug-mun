package main

import (
	"encoding/json"
	"reflect"
	"testing"
)

func TestCheckedSpans(t *testing.T) {
	const msg = "⚑ Budget £1,400.50. At 8:35 PM on April 12 for 21 days."
	a, e := fields("ab", msg, "cd", "Maybe the plate starts J2.")
	if e != nil || len(a) != 5 {
		t.Fatal(a, e)
	}
	if a[0].Value != "1,400.50" || a[1].Value != "8:35 PM" || a[2].Value != "April 12" || a[3].Value != "21 days" || a[4].Source != "cd" {
		t.Fatal(a)
	}
	for _, tamper := range []func(*span){
		func(x *span) { x.Source = "cd" }, func(x *span) { x.Start = -1 }, func(x *span) { x.End++ }, func(x *span) { x.Value = "7" }, func(x *span) { x.Field = "date" }, func(x *span) { x.End = len(msg) + 1 }, func(x *span) { x.Cue = "" }, func(x *span) { x.End -= 3; x.Value = "1,400" },
	} {
		x := a[0]
		tamper(&x)
		if x.valid("ab", msg) {
			t.Errorf("accepted %+v", x)
		}
	}
	for _, pair := range [][2]string{{"ab", "reply"}, {"", "reply"}, {"cd", ""}} {
		if _, e := fields("ab", msg, pair[0], pair[1]); e == nil {
			t.Fatal(pair)
		}
	}
}
func TestPresentation(t *testing.T) {
	raw := []row{{"source": "ab", "quote": "No clear view.", "replySource": "cd", "reply": "Plate starts J2."}}
	a, _ := fields("ab", "No clear view.", "cd", "Plate starts J2.")
	b, _ := json.Marshal(a)
	anno := row{"source": "ab", "owner": "ab", "spans": string(b)}
	var input []row
	for _, v := range []string{"raw", "fields", "both"} {
		got, err := show(raw, []row{anno}, v)
		if err != nil {
			t.Fatal(err)
		}
		if v == "raw" && !reflect.DeepEqual(raw, got) {
			t.Fatal(got)
		}
		if v == "fields" {
			input = got
			if got[0]["quote"] != nil || got[0]["reply"] != nil {
				t.Fatal(got)
			}
		}
		if v == "both" && (got[0]["quote"] != raw[0]["quote"] || got[0]["reply"] != raw[0]["reply"] || !reflect.DeepEqual(got[0]["mentions"], a)) {
			t.Fatal(got)
		}
	}
	for _, bad := range [][]row{nil, {anno, anno}, {{"source": "ab", "owner": "ab", "spans": "[]"}}, {{"source": "ab", "owner": "xy", "spans": string(b)}}} {
		if _, err := show(raw, bad, "fields"); err == nil {
			t.Fatal(bad)
		}
	}
	q := func(id string) string { return "What plate characters are stated in report " + id + " alone?" }
	if _, why := bind(q("ab"), input); why != "missing binding" {
		t.Fatal(why)
	}
	if x, why := bind(q("cd"), input); why != "" || x.Value != "J2" || x.Source != "cd" {
		t.Fatal(x, why)
	}
	if _, why := bind("not "+q("cd"), input); why != "unsupported request" {
		t.Fatal(why)
	}
	for msg, want := range map[string]string{"Plate starts J2. Plate starts Y7.": "multiple mentions", "First two J2.": "unbound object", "Unknown.": "missing binding"} {
		_, why := bind(q("ab"), []row{{"mentions": extract("ab", msg)}})
		if why != want {
			t.Fatal(msg, why)
		}
	}
}
