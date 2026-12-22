package main

import (
	"slices"
	"testing"
)

func TestPlanLineage(t *testing.T) {
	t.Setenv("DIAL_PLANS", "1")
	var h []account
	for i, line := range []string{
		"My visit to River House on 2028-02-29 is at 10 AM.",
		"Correction: my visit to River House on 2028-02-29 is at 11 AM instead of 10 AM.",
		"I rescheduled my visit to River House on 2028-02-29 from 11 AM to 1 PM.",
		"I am available for my visit to River House on 2028-02-29 at 3 PM.",
		"I visited River House on 2028-02-29 at 1:15 PM.",
		"Correction: my visit to River House on 2028-02-29 is at 12 PM instead of 1 PM.",
	} {
		a, ok := identify(string(rune('a'+i)), "author", line, i+1)
		if !ok {
			t.Fatal(i)
		}
		h = append(h, resolve(a, h))
	}
	if h[1].Replaces != "a" || h[2].Replaces != "" || h[2].MovedFrom != "b" || h[5].Replaces != "c" || h[5].MovedFrom != "" {
		t.Fatal(h)
	}
	g := classify(h)
	if g.State != "corrected with independent roles" || len(g.Accounts) != 6 {
		t.Fatal(g)
	}
	for q, id := range map[string]string{
		"What was the original visit time?": "b",
		"When is my visit?":                 "f",
		"When did I actually visit?":        "e",
		"When am I free?":                   "d",
	} {
		if !slices.Equal(focusIDs(q, []contest{g}), []string{id}) {
			t.Fatal(q)
		}
	}
	if len(focusIDs("When did I actually visit?", []contest{classify(h[:4])})) != 0 {
		t.Fatal("inferred attendance")
	}
	if relevant("What time is my visit to River House on 2028-03-01?", h[0], "") {
		t.Fatal("date leakage")
	}
	for _, body := range []string{
		"I might have rescheduled my visit to River House on 2028-02-29 from 10 AM to 11 AM.",
		"Did I visit River House on 2028-02-29 at 2 PM?",
		"I visited River House on 2027-02-29 at 11 AM.",
		"I did not move my visit to River House on 2028-02-29 from 10 AM to 11 AM.",
	} {
		if _, ok := identify("z", "author", body, 8); ok {
			t.Fatal(body)
		}
	}
}
func TestNoOpportunityToOverrule(t *testing.T) {
	t.Setenv("DIAL_PLANS", "1")
	a, _ := identify("1", "one", "My visit to Hill Hall on 2027-01-01 is at 1 PM.", 2)
	b, _ := identify("2", "one", "I moved my visit to Hill Hall on 2027-01-01 from 1 PM to 2 PM.", 3)
	if resolve(b, []account{a}).MovedFrom != "1" {
		t.Fatal("eligible change")
	}
	for _, mutate := range []func(*account){
		func(x *account) { x.Seq = 3 }, func(x *account) { x.Seq = 4 }, func(x *account) { x.Speaker = "two" },
		func(x *account) { x.Role = "availability" }, func(x *account) { x.Role = "reported visit" },
		func(x *account) { x.Slot = "other" }, func(x *account) { x.Value = "3 PM" },
	} {
		other := a
		mutate(&other)
		unresolved := resolve(b, []account{other})
		if unresolved.MovedFrom != "" || unresolved.Replaces != "" || classify([]account{other, unresolved}).State != "unresolved target" {
			t.Fatal(other, unresolved)
		}
	}
	dup := a
	dup.ID = "3"
	if resolve(b, []account{a, dup}).MovedFrom != "" {
		t.Fatal("not unique")
	}
	rows := []row{{"source": "1", "replySource": "r"}, {"source": "2"}, {"source": "3"}}
	if ids := messageOrder(prioritize(rows, []string{"3", "3", "missing"})); !slices.Equal(ids, []string{"3", "1", "r", "2"}) {
		t.Fatal(ids)
	}
}
