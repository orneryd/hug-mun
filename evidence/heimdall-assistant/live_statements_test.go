//go:build hugmunlive

package main

import (
	"context"
	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"strings"
	"testing"
)

type pairDB struct {
	*liveFixture
	which                  string
	sourceOnly, failSecond bool
}

func (d *pairDB) Query(ctx context.Context, db, stmt string, args row) ([]row, error) {
	if stmt == lookup {
		d.which = args["term"].(string)
	}
	v := d.version
	defer func() { d.version = v }()
	if d.which == "birch" {
		d.version = 0
	}
	rr, e := d.liveFixture.Query(ctx, db, stmt, args)
	if e != nil {
		return nil, e
	}
	if stmt == lookup {
		rr[0]["entity"] = d.which
	}
	if stmt == liveSupport && d.which == "birch" && d.failSecond {
		return nil, nil
	}
	if d.sourceOnly {
		if stmt == timeline {
			rr[0]["state"] = "original"
		}
		if stmt == liveSupport {
			rr[0]["observed"] = "original"
			rr[0]["quote"] = "report original"
		}
	}
	return rr, nil
}
func TestNarrate(t *testing.T) {
	p := &assistant{}
	p.model.Store(selected(t))
	if e := p.Start(); e != nil {
		t.Fatal(e)
	}
	action, ok := p.Actions()["narrate"]
	if !ok {
		t.Fatal("missing narrate action")
	}
	q := `What is the current status of "oak and ash" and what was the state of "birch" on 2022-12-12?`
	run := func(d *pairDB, s string) (*h.ActionResult, error) {
		return action.Handler(h.ActionContext{Context: context.Background(), Database: d, DatabaseAccessMode: auth.FullDatabaseAccessMode, ResolvedAccess: func(string) auth.ResolvedAccess { return auth.ResolvedAccess{Read: !d.denied} }, Params: row{"question": s}})
	}
	for _, at := range []int{1, 5, 7, 11} {
		for _, sourceOnly := range []bool{false, true} {
			d := &pairDB{liveFixture: &liveFixture{update: func(f *liveFixture) {
				if f.tokens == at {
					f.version++
				}
			}}, sourceOnly: sourceOnly}
			a, e := run(d, q)
			if e != nil || a.Data["result"] != "facts" {
				t.Fatal(at, a, e)
			}
			rows := a.Data["rows"].([]row)
			value := "updated"
			if sourceOnly {
				value = "original"
			}
			if len(rows) != 2 || rows[0]["attempts"] != 2 || rows[1]["attempts"] != 1 || rows[0]["value"] != value || rows[0]["citation"].(row)["source"] != "B" || rows[1]["citation"].(row)["source"] != "A" || a.Message != `"oak and ash" is marked "`+value+`" ["B"].
On 2022-12-12, "birch" was marked "original" ["A"].` {
				t.Fatal(at, a)
			}
		}
	}
	d := &pairDB{liveFixture: &liveFixture{}}
	for _, bad := range []string{"", "one", "a;b;c;d;e", `"a;b`, "a;;b", strings.Repeat("x", 1025)} {
		if a, e := run(d, bad); e == nil || a != nil || d.reads != 0 {
			t.Fatal(bad, a, e)
		}
	}
	for _, f := range []*liveFixture{{denied: true}, {update: func(f *liveFixture) {
		if f.tokens == 8 {
			f.denied = true
		}
	}}} {
		if a, e := run(&pairDB{liveFixture: f}, q); a != nil || e == nil || f.tokens == 0 && f.reads != 0 {
			t.Fatal(a, e)
		}
	}
	for _, bad := range []*pairDB{{liveFixture: &liveFixture{}, failSecond: true}, {liveFixture: &liveFixture{update: func(f *liveFixture) { f.version++ }}}} {
		a, e := run(bad, q)
		if e != nil || len(a.Data["rows"].([]row)) != 0 || a.Message != "unverified" && a.Message != "unstable" {
			t.Fatal(a, e)
		}
	}
}

type interruptedPair struct{ *pairDB }

func (d interruptedPair) FactProgress(ctx context.Context) error { return context.Canceled }

func TestNarrateInterrupt(t *testing.T) {
	p := &assistant{}
	p.model.Store(selected(t))
	if err := p.Start(); err != nil {
		t.Fatal(err)
	}
	c := h.ActionContext{Params: row{"question": `What is the current status of "oak"? What is the current status of "birch"?`}}
	if a, e := p.narrate(c); e == nil || a != nil {
		t.Fatal("accepted incomplete caller", a, e)
	}
	c.Context = context.Background()
	c.DatabaseAccessMode = auth.FullDatabaseAccessMode
	c.ResolvedAccess = func(string) auth.ResolvedAccess { return auth.ResolvedAccess{Read: true} }
	d := &pairDB{liveFixture: &liveFixture{}}
	c.Database = interruptedPair{d}
	if a, e := p.narrate(c); e == nil || a != nil || e.Error() != "generation interrupted" {
		t.Fatal("observer", a, e)
	}
	c.Database = d
	d.update = func(f *liveFixture) {
		if f.tokens == 1 {
			f.disagree = true
		}
	}
	if a, e := p.narrate(c); e != nil || a.Message != "unverified" || len(a.Data["rows"].([]row)) > 0 {
		t.Fatal("unsupported change", a, e)
	}
}
