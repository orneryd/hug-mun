package main

import "testing"

func TestBoundClause(t *testing.T) {
	t.Setenv("DIAL_CLAUSES", "1")
	const sentence = "I saw a truck, but I've never seen a driver. We might have more evidence."
	a, err := fields("observer", sentence, "reply", "I heard a sound.")
	if err != nil || len(a) != 4 {
		t.Fatal(err, a)
	}
	x := a[1]
	if x.Subject != "I" || x.Lead != "but " || x.Modifiers != "'ve never" || x.Predicate != "seen" || x.Complement != "a driver" || a[2].Modifiers != " might" || a[3].Source != "reply" {
		t.Fatal(a)
	}
	x.Modifiers = "'ve"
	if x.valid("observer", sentence) {
		t.Fatal("lost negative")
	}
	if len(clauses("key", "I saw a truck?")) != 0 {
		t.Fatal("admitted question")
	}
	if _, why := bind("What first-person clause is stated in report observer alone?", []row{{"mentions": a}}); why != "multiple mentions" {
		t.Fatal(why)
	}
	got, why := bind("What first-person clause is stated in report reply alone?", []row{{"mentions": a}})
	if why != "" || got.Value != "I heard a sound" || got.Source != "reply" {
		t.Fatal(got, why)
	}
	t.Setenv("DIAL_CLAUSES", "")
	if got := extract("observer", sentence); len(got) != 0 {
		t.Fatal("baseline changed", got)
	}
}

func TestSourceNamespace(t *testing.T) {
	seen := map[string]bool{}
	if registerSources(seen, "a", "b") != nil {
		t.Fatal("valid sources")
	}
	for _, pair := range [][2]string{{"c", "b"}, {"b", "c"}, {"a", ""}, {"c", "a"}, {"c", "c"}} {
		if registerSources(seen, pair[0], pair[1]) == nil || len(seen) != 2 {
			t.Fatal(pair)
		}
	}
}
