package main

import (
	"context"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

func TestPaths(t *testing.T) {
	got := intersect([]row{{"source": "b"}, {"source": "a"}, {"source": "c"}, {"source": "b"}}, []row{{"source": "b"}, {"source": "d"}}, []row{{"source": "a"}})
	if !reflect.DeepEqual(got, []string{"a", "b"}) {
		t.Fatal(got)
	}
	if len(intersect([]row{{"source": "one"}})) != 0 {
		t.Fatal("unlinked hit promoted")
	}
	if got := terms("My bicycle and their helmet at home. Helmet, helmet!"); !reflect.DeepEqual(got, []string{"bicycle", "helmet", "home", "their"}) {
		t.Fatal(got)
	}
}
func TestRequestScope(t *testing.T) {
	for _, x := range []struct{ q, want string }{
		{"need a value, not its source", "need a value ,   excluded  omitits omitsource"},
		{"not only red but blue", "not only red  but  blue"},
		{"omit red", " excluded  omitred"},
	} {
		if got := strings.TrimRight(scoped(x.q), " "); got != x.want {
			t.Errorf("%q => %q", x.q, got)
		}
	}
	var m head
	t.Setenv("DIAL_SCOPE", filepath.Join(t.TempDir(), "test"))
	if err := os.WriteFile(os.Getenv("DIAL_SCOPE"), []byte("{}"), 0600); err != nil {
		t.Fatal(err)
	}
	if m.load() == nil {
		t.Fatal("accepted foreign selector")
	}
}
func TestRefusalBeforeAccess(t *testing.T) {
	p := new(dials)
	for _, s := range []string{"no request", "DIAL {", "DIAL {\"arm\":\"delete\"}"} {
		if _, e := p.Respond(context.Background(), s); e == nil {
			t.Fatal(s)
		}
	}
	if _, e := p.open(h.ActionContext{}, false); e == nil {
		t.Fatal("missing principal")
	}
	if _, e := p.luna(h.ActionContext{}, "", row{"final": call{Rows: []row{{"quote": "different"}}}}); e == nil || e.Error() != "unmatched rows" {
		t.Fatal(e)
	}
}
func TestReservation(t *testing.T) {
	path := filepath.Join(t.TempDir(), "budget")
	for _, v := range []string{"-1", "8000000", "bad"} {
		if err := os.WriteFile(path, []byte(v), 0600); err != nil {
			t.Fatal(err)
		}
		if reserve(path, 1) == nil {
			t.Fatal("accepted", v)
		}
	}
	if err := os.WriteFile(path, []byte("0"), 0600); err != nil {
		t.Fatal(err)
	}
	if err := reserve(path, 1); err != nil {
		t.Fatal(err)
	}
	b, e := os.ReadFile(path)
	if e != nil || string(b) != "3585" {
		t.Fatal(string(b), e)
	}
}
