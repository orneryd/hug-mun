//go:build hugmunlive

package main

import (
	"context"
	"errors"
	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"strings"
	"testing"
)

type liveFixture struct {
	h.DatabaseRouter
	version, reads, tokens int
	denied, disagree       bool
	update                 func(*liveFixture)
}

func (d *liveFixture) DefaultDatabaseName() string              { return "nornic" }
func (d *liveFixture) ResolveDatabase(n string) (string, error) { return n, nil }
func (d *liveFixture) Query(ctx context.Context, db, q string, args row) ([]row, error) {
	if d.denied {
		panic("read after denial")
	}
	d.reads++
	state := "original"
	if d.version > 0 {
		state = "updated"
	}
	switch q {
	case lookup:
		return []row{{"entity": "one"}}, nil
	case timeline:
		return []row{{"claim": "a", "lo": "2001-01-01", "hi": "2099-01-01", "state": state}}, nil
	case guided:
		return []row{{"claim": "a"}}, nil
	case liveSupport:
		if d.disagree {
			state = "unrelated"
		}
		return []row{{"source": string(rune('A' + d.version)), "quote": "report " + state, "observed": state}}, nil
	}
	return nil, errors.New("unrequested statement")
}
func (d *liveFixture) FactProgress(ctx context.Context) error {
	d.tokens++
	if d.update != nil {
		d.update(d)
	}
	return nil
}
func (d *liveFixture) call(p *assistant, qs ...string) (*h.ActionResult, error) {
	return p.generate(h.ActionContext{Context: context.Background(), Database: d, DatabaseAccessMode: auth.FullDatabaseAccessMode, ResolvedAccess: func(string) auth.ResolvedAccess { return auth.ResolvedAccess{Read: !d.denied} }, Params: row{"questions": qs}})
}
func TestLiveRelease(t *testing.T) {
	p := &assistant{}
	p.model.Store(selected(t))
	if err := p.Start(); err != nil {
		t.Fatal(err)
	}
	q := `What is the current status of "item"?`
	if _, ok := p.Actions()["generate"]; !ok {
		t.Fatal("missing action")
	}
	for _, at := range []int{1, 5, 10} {
		d := &liveFixture{update: func(d *liveFixture) {
			if d.tokens == at {
				d.version++
			}
		}}
		got, e := d.call(p, q, q)
		if e != nil || got.Data["attempts"] != 2 || strings.Contains(got.Message, "original") {
			t.Fatal(at, e, got)
		}
		rows := got.Data["rows"].([]row)
		if len(rows) != 2 {
			t.Fatal(rows)
		}
		for _, r := range rows {
			c := r["citation"].(row)
			if r["value"] != "updated" || c["source"] != "B" || c["claim"] != "a" || c["entity"] != "one" || c["database"] != "nornic" {
				t.Fatal(rows)
			}
		}
	}
	for _, d := range []*liveFixture{{denied: true}, {update: func(d *liveFixture) { d.denied = true }}} {
		got, e := d.call(p, q)
		if got != nil || e == nil || d.tokens == 0 && d.reads != 0 {
			t.Fatal(got, e, d)
		}
	}
	for _, d := range []*liveFixture{{disagree: true}, {update: func(d *liveFixture) { d.version++ }}} {
		got, e := d.call(p, q)
		if e != nil || got.Data["result"] == "facts" || len(got.Data["rows"].([]row)) != 0 {
			t.Fatal(got, e)
		}
	}
}

func TestLiveBoundary(t *testing.T) {
	p := &assistant{}
	p.model.Store(selected(t))
	if err := p.Start(); err != nil {
		t.Fatal(err)
	}
	d := &liveFixture{}
	if _, err := p.generate(h.ActionContext{}); err == nil {
		t.Fatal("expected missing caller error")
	}
	for _, qs := range [][]string{nil, {""}, {"1", "2", "3", "4", "5"}, {strings.Repeat("x", 1025)}} {
		if _, err := d.call(p, qs...); err == nil || d.reads != 0 {
			t.Fatal(qs, err)
		}
	}
	if x := questions([]any{"a", "b"}); len(x) != 2 || x[1] != "b" {
		t.Fatal(x)
	}
	if questions(1) != nil || questions(make([]any, 5)) != nil {
		t.Fatal("bad batch")
	}
	got, err := d.call(p, `Do not look up "item".`)
	if err != nil || got.Message != "blocked" || d.reads > 0 {
		t.Fatal(got, err)
	}
	got, err = d.call(p, `Count "hoists" records.`)
	if err != nil || got.Message != "clarify" || d.reads > 0 {
		t.Fatal(got, err)
	}
	for _, bits := range []int{2, 8} {
		if surface(bits, "now").next(start, true) != status || surface(bits, "on 2022-01-01").next(start, true) != dated || surface(bits, "now").next(valueSlot, false) != hold {
			t.Fatal(bits)
		}
	}
	l := &liveRead{DatabaseRouter: d, name: "allowed"}
	if _, err := l.Query(context.Background(), "wrong", lookup, nil); err == nil {
		t.Fatal("accepted database switch")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := l.Query(ctx, "allowed", lookup, nil); !errors.Is(err, context.Canceled) {
		t.Fatal(err)
	}
	got, err = d.call(p, `What was the state of "item" on 2022-12-12?`)
	if err != nil || got.Message != `As of 2022-12-12 "original" ["A"]` {
		t.Fatal(got, err)
	}
}

type aliasFixture struct {
	*liveFixture
	exact bool
}

func (d *aliasFixture) Query(ctx context.Context, db, stmt string, args row) ([]row, error) {
	if stmt != mentions {
		return d.liveFixture.Query(ctx, db, stmt, args)
	}
	var rows []row
	for _, term := range args["terms"].([]any) {
		if term == "red cart" || d.exact && term == "red cart's" {
			rows = append(rows, row{"entity": term, "term": term})
		}
	}
	return rows, nil
}
func TestLivePossessive(t *testing.T) {
	p := &assistant{}
	p.model.Store(selected(t))
	if err := p.Start(); err != nil {
		t.Fatal(err)
	}
	d := &aliasFixture{liveFixture: &liveFixture{}}
	c := h.ActionContext{Context: context.Background(), Database: d, DatabaseAccessMode: auth.FullDatabaseAccessMode, ResolvedAccess: func(string) auth.ResolvedAccess { return auth.ResolvedAccess{Read: true} }, Params: row{"questions": []any{"What is red cart's current status?"}}}
	got, e := p.generate(c)
	if e != nil || got.Message == "unknown" || got.Data["result"] != "facts" {
		t.Fatal(got, e)
	}
	d.exact = true
	d.reads = 0
	got, e = p.generate(c)
	if e != nil || got.Message != "ambiguous" || d.reads != 0 {
		t.Fatal(got, e, d.reads)
	}
}
