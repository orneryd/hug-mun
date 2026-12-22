package main

import (
	"encoding/json"
	"reflect"
	"testing"
)

func TestCompetingAccounts(t *testing.T) {
	const line = "My visit to Bay Hall on 2027-02-22 is at 2 PM."
	const update = "Correction: my visit to Bay Hall on 2027-02-22 is at 3 PM instead of 2 PM."
	first, ok := identify("a", "Kim", line, 4)
	if !ok {
		t.Fatal("dated plan missed")
	}
	next, ok := identify("b", "Kim", update, 5)
	if !ok {
		t.Fatal("correction missed")
	}
	two := resolve(next, []account{first})
	if two.Replaces != "a" || next.Replaces != "" {
		t.Fatal("target")
	}
	last, _ := identify("c", "Kim", "Correction: my visit to Bay Hall on 2027-02-22 is at 6 PM instead of 3 PM.", 7)
	history := []account{first, two, resolve(last, []account{first, two})}
	if got := activeAccounts(history); len(got) != 1 || got[0].ID != "c" || classify(history).State != "explicit correction" || len(history) != 3 {
		t.Fatal("chain")
	}
	dup := first
	dup.ID = "same"
	if resolve(next, []account{first, dup}).Replaces != "" {
		t.Fatal("ambiguous target")
	}
	for _, tc := range []struct {
		body, speaker string
		seq           int
	}{
		{update, "Kim", 4}, {update, "Kim", 3}, {update, "Sal", 5},
		{"My visit to Bay Hall on 2027-02-22 is at 3 PM.", "Kim", 5},
		{"My visit to Bay Hall on 2027-02-22 is at 3 PM instead of 2 PM.", "Kim", 5},
		{"Correction: my visit to Bay House on 2027-02-22 is at 3 PM instead of 2 PM.", "Kim", 5},
		{"Correction: my visit to Bay Hall on 2027-02-23 is at 3 PM instead of 2 PM.", "Kim", 5},
		{"Correction: my visit to Bay Hall on 2027-02-22 is at 3 PM instead of 1 PM.", "Kim", 5},
		{"Correction: my visit to Bay Hall on 2027-02-22 is at 2:00 PM instead of 2 PM.", "Kim", 5},
		{"I did not say " + update, "Kim", 5},
		{"Correction: my visit to Bay Hall on 2027-02-30 is at 3 PM instead of 2 PM.", "Kim", 5},
	} {
		a, found := identify("b", tc.speaker, tc.body, tc.seq)
		if found && resolve(a, []account{first}).Replaces != "" {
			t.Fatal(tc)
		}
	}
	var stored, given []row
	for i, a := range []account{first, two} {
		b, _ := json.Marshal(a)
		stored = append(stored, row{"source": a.ID, "detail": string(b), "slot": a.Slot, "replaces": a.Replaces, "assessment": classify(history[:i+1]).State})
		given = append(given, row{"source": a.ID, "speaker": "Kim", "seq": a.Seq, "quote": []string{line, update}[i]})
	}
	g, e := checkAccounts(stored, given, true)
	if e != nil || len(g) != 1 || g[0].State != "explicit correction" {
		t.Fatal(g, e)
	}
	if _, e := checkAccounts(stored[1:], given[1:], true); e == nil {
		t.Fatal("dangling replacement")
	}
	if _, e := checkAccounts(stored[:1], given, true); e == nil {
		t.Fatal("missing row")
	}
	stored[1]["assessment"] = "unresolved conflict"
	if _, e := checkAccounts(stored, given, true); e == nil {
		t.Fatal("wrong receipt state")
	}
	stored[1]["assessment"] = "explicit correction"
	stored[1]["replaces"] = "other"
	if _, e := checkAccounts(stored, given, true); e == nil {
		t.Fatal("modified edge")
	}
	if len(requestedSlots("What time is my visit to Bay Hall in report a alone?", given)) != 0 {
		t.Fatal("scope")
	}
	if !reflect.DeepEqual(requestedSlots("What time is my visit to Bay Hall?", given), []string{first.Slot}) {
		t.Fatal("slot")
	}
}

func TestContestedRelease(t *testing.T) {
	a, _ := identify("a", "Rae", "I'm planning to visit Birch House next Tuesday at 3 PM.", 1)
	b, _ := identify("b", "Rae", "I will be free at 4 PM next Tuesday for my Birch House visit.", 2)
	if a.Slot == "" || a.Slot != b.Slot || a.Role == b.Role {
		t.Fatal("intent and availability")
	}
	links := []contest{classify([]account{a, b})}
	plain := proposal{Status: "supported", Claims: []claim{{"one", []citation{{"a", "at 3 PM"}}}}}
	if guarded(plain, "supported", links) != "unresolved" || guarded(proposal{}, "unknown", links) != "unknown" {
		t.Fatal("one-sided release")
	}
	plain.Status = "conflict"
	plain.Claims = append(plain.Claims, claim{"two", []citation{{"b", "at 14 PM"}}})
	if guarded(plain, "conflict", links) != "missing alternative" {
		t.Fatal("substring")
	}
	plain.Claims[1].Refs[0].Quote = "free at 4 PM"
	if guarded(plain, "conflict", links) != "conflict" {
		t.Fatal("paired")
	}
	b.Replaces = "a"
	links = []contest{classify([]account{a, b})}
	if guarded(plain, "conflict", links) != "stale conflict" || guarded(proposal{Claims: plain.Claims[:1]}, "supported", links) != "missing alternative" {
		t.Fatal("stale")
	}
	x, ok := identify("x", "w", "At Vale a blue car, first two F2.", 5)
	y, also := identify("y", "n", "At Vale a red car, plate starts F2M.", 7)
	if !ok || !also || x.Slot != y.Slot || classify([]account{x, y}).State == "" {
		t.Fatal("provisional vehicle")
	}
	for _, v := range []string{"Repeating a report at Vale a blue car, first two F2.", "At Vale a blue or green car, first two F2.", "At Vale a blue car, ends in F2."} {
		if _, ok := identify("z", "new", v, 8); ok {
			t.Fatal(v)
		}
	}
}
