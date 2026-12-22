package main

import (
	"encoding/json"
	"testing"
)

func TestCitationGate(t *testing.T) {
	rows := []row{{"source": "u1", "quote": "I never arrived.", "replySource": "a2", "reply": "You planned a visit."}}
	ref := citation{"u1", "never arrived"}
	reply := citation{"a2", "planned a visit"}
	try := func(want, status, scope string, cs ...claim) {
		t.Helper()
		b, _ := json.Marshal(proposal{Status: status, Claims: cs})
		d, why := inspect(string(b), "completed", scope, rows)
		if why != want || want != "supported" && want != "conflict" && len(d.Claims) != 0 {
			t.Fatal(want, why, d)
		}
	}
	a := claim{"The person denied arriving.", []citation{ref}}
	b := claim{"The reply mentions a plan.", []citation{reply}}
	try("supported", "supported", "", a, b)
	try("scope", "supported", "u1", a, b)
	try("missing", "supported", "")
	try("unknown", "unknown", "", a)
	try("missing", "conflict", "", a, a)
	try("conflict", "conflict", "", a, b)
	try("inline", "supported", "", claim{"see a2", a.Refs})
	for _, c := range []struct {
		why string
		r   citation
	}{
		{"address", citation{"u2", ref.Quote}}, {"quote", citation{"a2", ref.Quote}}, {"quote", citation{"u1", "never…arrived"}}, {"quote", citation{"u1", ""}}, {"quote", citation{"u1", "I"}}} {
		try(c.why, "supported", "", a, claim{"extra", []citation{c.r}})
	}
	for _, raw := range []string{"{} {}", "bad", "{\"extra\":1}"} {
		if _, why := inspect(raw, "completed", "", rows); why != "format" {
			t.Fatal(why)
		}
	}
	if _, why := inspect("{}", "incomplete", "", rows); why != "format" {
		t.Fatal(why)
	}
}
func TestFollowScopeAndFreshness(t *testing.T) {
	a, b := row{"source": "k", "quote": "early"}, row{"source": "n", "quote": "late"}
	changed := row{"source": "k", "quote": "revised"}
	base := []row{a}
	u, e := extend(base, []row{a, b})
	if e != nil || len(u) != 2 || len(base) != 1 || !unchanged(u, []row{b, a}) {
		t.Fatal(e, u)
	}
	if unchanged(u, []row{b, changed}) || unchanged(u, []row{a, a}) || unchanged(u, base) {
		t.Fatal("freshness")
	}
	if _, e := extend(base, []row{changed}); e == nil {
		t.Fatal("substitution")
	}
	if _, e := sources([]row{a, a}); e == nil {
		t.Fatal("duplicate")
	}
	q := "What plate characters are stated in report k alone?"
	if id := target(q); id != "k" || len(scopedRows(u, id)) != 1 || len(scopedRows(u, "z")) != 0 {
		t.Fatal(id)
	}
	if why, s := cue(q, proposal{Search: "other"}, "unknown", base); why != "named" || s != "report k" {
		t.Fatal(why, s)
	}
	if why, _ := cue("Who visited?", proposal{}, "supported", base); why != "" {
		t.Fatal(why)
	}
	if why, s := cue("When did they visit?", proposal{}, "supported", base); why != "multiple" || s == "" {
		t.Fatal(why, s)
	}
	if why, s := cue("Who visited?", proposal{Search: "arrival"}, "unknown", base); why != "unknown" || s != "arrival" {
		t.Fatal(why, s)
	}
}
