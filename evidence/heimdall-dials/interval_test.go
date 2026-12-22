package main

import "testing"

func TestRevisedBindings(t *testing.T) {
	c := claim{"Report r03 states R2", []citation{{"r03", "R2 at the start"}}}
	if !linked(c) {
		t.Fatal("lost matching address or quoted code")
	}
	for _, s := range []string{"Report r04 states R2", "Report r03 states R3", "See u23", "Report r03 says r2"} {
		c.Text = s
		if linked(c) {
			t.Fatal(s)
		}
	}
}
func TestElapsed(t *testing.T) {
	for _, x := range []struct {
		a, b, n string
		ok      bool
	}{
		{"April 30", "May 1", "32 days", false},
		{"April 30, 2024", "May 1, 2024", "32 days", false},
		{"April 30, 2024", "May 1, 2024", "1 day", true},
		{"April 30, 2024", "May 1, 2024", "0.1 day", false},
		{"April 30, 2024", "August 30", "4 months", false},
		{"April 30, 2024", "August 31, 2024", "4 months", false},
		{"April 30, 2024", "August 30, 2024", "4 months", true},
		{"2024-02-28", "2024-03-01", "2 days", true},
		{"2024-02-28", "2024-03-01", "1 day", false},
		{"2024-02-28", "2024-03-06", "1 week", true},
		{"2024-02-28", "2025-02-28", "1 year", true},
		{"2024-02-30", "2024-03-01", "1 day", false},
	} {
		if got := intervalOK("How long between the two?", []claim{{x.n, []citation{{"s", x.a}, {"t", x.b}}}}); got != x.ok {
			t.Fatal(x, got)
		}
	}
}
