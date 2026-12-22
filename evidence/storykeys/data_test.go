//go:build storykeys

package storykeys

import (
	"bufio"
	"crypto/sha256"
	"encoding/csv"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

type passage struct {
	Scope, Key, Speaker, SHA256, Text string
	Tick                              int64
	Original, Index, Anchor, Path     any
}
type mark struct {
	ID, Source, Entity, Event, Role, Time, Precision, Link, Target, Anchor string
	Start, End                                                             int // UTF-8 byte offsets into Text
}
type report struct {
	Claim   mark
	Passage passage
	Reply   *passage `json:",omitempty"`
}
type query struct {
	Scope, Name, Entity, Event, Role string
	Cutoff, Lo, Hi                   int64
	Order                            string
}

func must(e error) {
	if e != nil {
		panic(e)
	}
}
func hash(b []byte) string { return fmt.Sprintf("%x", sha256.Sum256(b)) }
func encode(x any) string  { b, e := json.Marshal(x); must(e); return string(b) }
func load(dir, name string, v any) {
	b, e := os.ReadFile(filepath.Join(dir, name))
	must(e)
	must(json.Unmarshal(b, v))
}
func table(name string, n int) [][]string {
	f, e := os.Open(filepath.Join(study, name+".tsv"))
	must(e)
	defer f.Close()
	r := csv.NewReader(f)
	r.Comma = '\t'
	r.FieldsPerRecord = n
	rows, e := r.ReadAll()
	must(e)
	return rows[1:]
}
func number(s string) int64 { v, e := strconv.ParseInt(s, 10, 64); must(e); return v }

const study = "../../notes/ai-generated/story-keys"

func requests(scope string) []query {
	var qs []query
	for _, v := range table("requests", 9) {
		if v[0] == scope {
			qs = append(qs, query{scope, v[1], v[2], v[3], v[4], number(v[5]), number(v[6]), number(v[7]), v[8]})
		}
	}
	return qs
}
func sources(dir, name string) []passage {
	var manifest map[string]string
	load(study, "manifest.json", &manifest)
	data, e := os.ReadFile(filepath.Join(dir, name+".jsonl"))
	must(e)
	if hash(data) != manifest[name] {
		panic("source revision drift " + name)
	}
	d := json.NewDecoder(bufio.NewReader(strings.NewReader(string(data))))
	seen := map[string]bool{}
	var out []passage
	for {
		var p passage
		e := d.Decode(&p)
		if e == io.EOF {
			break
		}
		must(e)
		if p.Scope != name || p.Key == "" || seen[p.Key] || p.Speaker == "" || p.Tick <= 0 || p.SHA256 != hash([]byte(p.Text)) {
			panic("source identity")
		}
		seen[p.Key] = true
		out = append(out, p)
	}
	return out
}

// Zero means unordered. Never fill an absent year from a report anchor.
func stamp(m mark) int64 {
	switch m.Precision {
	case "minute_tick", "derived_tick":
		return number(m.Time)
	case "day", "minute":
		layout := "2006-01-02"
		if m.Precision == "minute" {
			layout = time.RFC3339
			if len(m.Time) == 22 {
				layout = "2006-01-02T15:04Z07:00"
			}
		}
		d, e := time.Parse(layout, m.Time)
		must(e)
		return number(d.Format("20060102"))
	case "unknown", "no_year", "relative", "year", "approx_tick":
		return 0
	default:
		panic("unrecognized precision")
	}
}
func bind(rows []passage, marks []mark) ([]report, error) {
	byID := map[string]int{}
	prior := map[string]report{}
	for i, p := range rows {
		byID[p.Key] = i
	}
	var out []report
	for _, m := range marks {
		i, ok := byID[m.Source]
		if !ok || m.ID == "" || m.Event == "" || m.Entity == "" || m.Role == "" || m.Precision == "" || m.Anchor == "" || (m.Time == "") != (m.Precision == "unknown") {
			return nil, errors.New("missing field or source")
		}
		p := rows[i]
		if _, ok = prior[m.ID]; ok || strings.Count(p.Text, m.Anchor) != 1 || p.Speaker == "assistant" {
			return nil, fmt.Errorf("ambiguous binding %s", m.ID)
		}
		m.Start = strings.Index(p.Text, m.Anchor)
		m.End = m.Start + len(m.Anchor)
		if (m.Link == "") != (m.Target == "") {
			return nil, errors.New("incomplete link")
		}
		if m.Target != "" {
			old, exists := prior[m.Target]
			if !exists || old.Passage.Tick > p.Tick || old.Claim.Entity != m.Entity {
				return nil, errors.New("unbound predecessor")
			}
		}
		r := report{m, p, nil}
		prior[m.ID] = r
		out = append(out, r)
	}
	return out, nil
}
func annotations(name string) []mark {
	var ms []mark
	for _, v := range table("marks", 11) {
		if v[0] == name {
			ms = append(ms, mark{ID: v[1], Source: v[2], Entity: v[3], Event: v[4], Role: v[5], Time: v[6], Precision: v[7], Link: v[8], Target: v[9], Anchor: v[10]})
		}
	}
	return ms
}
