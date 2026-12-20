package main

import "testing"

// Enumerate the independent admission fields even if the reviewer always
// recommends correcting a record.
func TestAmendment(t *testing.T) {
	old := props{"source": "R1", "lo": "2026-01-04", "hi": "2026-01-08", "value": "testing"}
	for fields := range 128 {
		p := proposal{Ref: "R1", Start: "2026-01-04", End: "2026-01-08", Kind: "STATE", Authorized: true, Value: "paused"}
		vote := "CORRECT"
		if fields&1 != 0 {
			vote = "HOLD"
		}
		if fields&2 != 0 {
			p.Authorized = false
		}
		if fields&4 != 0 {
			p.Ref = "R9"
		}
		if fields&8 != 0 {
			p.Start = "2026-01-05"
		}
		if fields&16 != 0 {
			p.End = "2026-01-09"
		}
		if fields&32 != 0 {
			p.Kind = "CURRENT"
		}
		if fields&64 != 0 {
			p.Value = "testing"
		}
		if allow(p, vote, old) != (fields == 0) {
			t.Fatalf("unexpected admission with difference mask %07b", fields)
		}
	}
}
