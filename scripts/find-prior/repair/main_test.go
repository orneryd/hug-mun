package main

import "testing"

func TestCandidatePeriod(t *testing.T) {
	c := claim{"prior", "bike", "status", "testing", 4, 8}
	for lo := 1; lo <= 10; lo++ {
		for hi := 1; hi <= 10; hi++ {
			for mask := 0; mask < 16; mask++ {
				a := amendment{Lo: lo, Hi: hi, Subject: c.subject, Facet: c.facet, Old: c.value, Pointer: mask&8 != 0}
				if mask&1 != 0 {
					a.Subject = "different"
				}
				if mask&2 != 0 {
					a.Facet = "different"
				}
				if mask&4 != 0 {
					a.Old = "different"
				}
				want := lo < hi && mask == 0
				for d := lo; d < hi; d++ {
					want = want && d >= 4 && d <= 7
				}
				if c.eligible(a) != want {
					t.Fatalf("wrong match for %+v", a)
				}
			}
		}
	}
}
