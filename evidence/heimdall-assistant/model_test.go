package main

import (
	"bufio"
	"encoding/json"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func selected(t testing.TB) *router {
	t.Helper()
	path := os.Getenv("ASSISTANT_MODEL")
	if path == "" {
		t.Skip("Set ASSISTANT_MODEL to a checked model file")
	}
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	r, err := load(string(b))
	if err != nil {
		t.Fatal(err)
	}
	return r
}
func TestParity(t *testing.T) {
	r := selected(t)
	path := os.Getenv("ASSISTANT_PREDICTIONS")
	if path == "" {
		t.Skip("set ASSISTANT_PREDICTIONS to the Python predictions")
	}
	f, err := os.Open(filepath.Clean(path))
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	s := bufio.NewScanner(f)
	n := 0
	for s.Scan() {
		var rec struct{ Text, Choice string }
		if e := json.Unmarshal(s.Bytes(), &rec); e != nil {
			t.Fatal(e)
		}
		n++
		if x := r.choose(rec.Text); x != rec.Choice {
			t.Fatalf("prediction %d: %s != %s", n, x, rec.Choice)
		}
	}
	if s.Err() != nil || n == 0 {
		t.Fatal(n, s.Err())
	}
	t.Log("matching decisions", n)
}
func TestLifecycle(t *testing.T) {
	var p assistant
	if _, err := load("bad"); err == nil {
		t.Fatal("invalid artifact")
	}
	if p.Start() == nil || p.Health().Healthy || p.Configure(nil) == nil {
		t.Fatal("uninitialized")
	}
	if _, e := p.ask(h.ActionContext{}); e == nil {
		t.Fatal("no caller")
	}
	if e := p.Stop(); e != nil || p.Initialize(h.SubsystemContext{}) == nil {
		t.Fatal("initialized after stop")
	}
	if p.Shutdown() != nil || p.Status() != h.StatusStopped {
		t.Fatal("shutdown")
	}
}
func TestAnswers(t *testing.T) {
	r := selected(t)
	noRead := func(string, row) ([]row, error) { t.Fatal("unexpected read"); return nil, nil }
	for _, q := range []string{`Cancel lookup of "Eda".`, `Delete "Eda".`, `Do not retrieve "Eda".`} {
		a, err := answer(r, q, "", "", noRead)
		if err != nil || a["result"] != "blocked" {
			t.Fatal(q, a, err)
		}
	}
	for _, tc := range []struct{ q, op string }{
		{"What is the current status of [term]?", "now"},
		{"What was the state of [term] on [date]?", "at"},
		{"Show the timeline of [term].", "history"},
		{"Cite the current status of [term].", "evidence"},
		{"Count [term] records.", "count"},
		{"List the identifiers for [term].", "list"},
	} {
		if got := r.choose(tc.q); got != tc.op {
			t.Error(tc.q, got)
		}
	}
	f := func(s string, args row) ([]row, error) {
		if strings.Contains(s, "Eda") {
			t.Fatal("interpolation")
		}
		if s == lookup || s == mentions {
			return []row{{"entity": "1"}, {"entity": "2"}}, nil
		}
		t.Fatal("should abstain before timeline")
		return nil, nil
	}
	for _, q := range []string{`What is the current status of "Eda"?`, "What is the current status of Eda?"} {
		a, e := answer(r, q, "", "", f)
		if e != nil || a["result"] != "ambiguous" {
			t.Fatal(a, e)
		}
	}
}
func TestTimeline(t *testing.T) {
	src := row{"source": "c1", "quote": "text"}
	day := "2026-12-21"
	for _, scenario := range []string{"status", "evidence", "unverified", "unknown", "conflict", "disagreement", "bound", "history"} {
		read := func(s string, args row) ([]row, error) {
			switch s {
			case timeline:
				rows := []row{{"claim": "old", "lo": "2025-01-01", "hi": day, "state": "off"}, {"claim": "current", "lo": day, "hi": "2027-01-01", "state": "on"}}
				switch scenario {
				case "unknown":
					return rows[:1], nil
				case "conflict":
					rows[0]["hi"] = "2027-01-01"
				case "bound":
					return make([]row, 9), nil
				}
				return rows, nil
			case guided:
				if scenario == "unknown" || scenario == "disagreement" {
					return nil, nil
				}
				rows := []row{{"claim": "current"}}
				if scenario == "conflict" {
					rows = append(rows, row{"claim": "old"})
				}
				return rows, nil
			case supporting:
				if scenario == "unverified" {
					return nil, nil
				}
				return []row{src}, nil
			}
			t.Fatal(s)
			return nil, nil
		}
		op := "now"
		if scenario == "evidence" || scenario == "history" {
			op = scenario
		}
		got, e := temporal(op, "a", day, read)
		if e != nil || got["result"] != scenario {
			t.Fatal(scenario, got, e)
		}
		if scenario == "status" || scenario == "evidence" {
			want := "on"
			if scenario == "evidence" {
				want = "text"
			}
			if got["rows"].([]row)[0]["value"] != want {
				t.Fatal(got)
			}
		}
	}
}
func BenchmarkChoose(b *testing.B) {
	r := selected(b)
	b.ReportAllocs()
	for b.Loop() {
		if r.choose("What is the current status of [term]?") != "now" {
			b.FailNow()
		}
	}
}

func BenchmarkPanel(b *testing.B) {
	r := selected(b)
	f, err := os.Open(os.Getenv("ASSISTANT_PREDICTIONS"))
	if err != nil {
		b.Fatal(err)
	}
	defer f.Close()
	var inputs []string
	s := bufio.NewScanner(f)
	for s.Scan() {
		var rec struct{ Text string }
		if err := json.Unmarshal(s.Bytes(), &rec); err != nil {
			b.Fatal(err)
		}
		inputs = append(inputs, rec.Text)
	}
	if s.Err() != nil || len(inputs) == 0 {
		b.Fatal("no workload")
	}
	b.ReportAllocs()
	i := 0
	for b.Loop() {
		r.choose(inputs[i%len(inputs)])
		i++
	}
}

func TestScope(t *testing.T) {
	r := selected(t)
	for _, tc := range []struct{ q, want string }{
		{`Please send back the status of "sender".`, "status"},
		{`My question about the "sender" concerns its most recent state.`, "status"},
		{`For the "source", could I have the status as it stands?`, "status"},
		{`Send "sender" to the archive.`, "blocked"},
	} {
		answerRow, err := answer(r, tc.q, "", "2026-12-21", func(s string, args row) ([]row, error) {
			switch s {
			case lookup:
				return []row{{"entity": "1"}}, nil
			case timeline:
				return []row{{"claim": "1", "lo": "2025-01-01", "hi": "2027-01-01", "state": "done"}}, nil
			case guided:
				return []row{{"claim": "1"}}, nil
			case supporting:
				return []row{{"source": "id", "quote": "words"}}, nil
			}
			t.Fatal("unexpected read")
			return nil, nil
		})
		if err != nil || answerRow["result"] != tc.want {
			t.Error(tc.q, answerRow, err)
		}
	}
}

func TestWholeRecordScope(t *testing.T) {
	r := selected(t)
	got, e := answer(r, `Walk me through what became of the "property", step by step.`, "", "", func(string, row) ([]row, error) { t.Fatal("unrequested read"); return nil, nil })
	if e != nil || got["result"] != "clarify" {
		t.Fatal(got, e)
	}
}
