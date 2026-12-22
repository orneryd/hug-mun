package main

import "testing"

func TestMatchPresentation(t *testing.T) {
	a := row{"source": "a", "quote": "first"}
	b := row{"source": "b", "quote": "second"}
	prior := []row{a, b}
	fresh, e := align(prior, []row{b, a})
	if e != nil || fresh[0]["quote"] != "first" {
		t.Fatal(fresh, e)
	}
	for _, bad := range [][]row{{a}, {b, b}, {a, {"source": "b", "quote": "changed"}}, {a, {"source": "x", "quote": "second"}}} {
		if _, e := align(prior, bad); e == nil {
			t.Fatal(bad)
		}
	}
}

func TestReaderEffort(t *testing.T) {
	for _, x := range []struct {
		prompt, setting, want string
		limit                 int
	}{
		{verifyPrompt, "", "medium", 4096},
		{verifyPrompt, "none", "none", 768},
		{viewInstruction, "", "none", 768},
		{instruction, "medium", "medium", 4096},
	} {
		got, n, e := readerSettings(x.prompt, x.setting)
		if e != nil || got != x.want || n != x.limit {
			t.Fatal(got, n, e)
		}
	}
	if _, _, e := readerSettings(verifyPrompt, "typo"); e == nil {
		t.Fatal("silent change of effort")
	}
}
