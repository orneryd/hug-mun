//go:build storykeys

package storykeys

import (
	"encoding/csv"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"unicode/utf8"
)

const dual = "../../notes/ai-generated/dual-paths"

type dialQuery struct {
	Question             string
	Parts, Intents, Days []string
}

type dialRead struct {
	Bodies                                                         map[string][]string
	Walks, Empty, TopicScopes, IntentScopes, DayScopes, AbsentKeys int
}

func facets(t *testing.T, panel string, rows []passage) []report {
	t.Helper()
	name := panel
	var prior []report
	if panel[1:] == "05" {
		name = "R05"
		prior = blindMarks(t, panel, rows)
	}
	return readFacets(t, dual, name, rows, prior, false)
}
func readFacets(t *testing.T, dir, name string, rows []passage, prior []report, single bool) []report {
	t.Helper()
	f, e := os.Open(filepath.Join(dir, name+".tsv"))
	must(e)
	defer f.Close()
	parser := csv.NewReader(f)
	parser.Comma = '\t'
	parser.FieldsPerRecord = 6
	lines, e := parser.ReadAll()
	must(e)
	stride := 2
	if single {
		stride = 1
	}
	if (len(lines)-1)*stride != len(rows) {
		t.Fatal("incomplete map")
	}
	var marks []mark
	for i, line := range lines[1:] {
		p := rows[stride*i]
		lo, hi := number(line[4]), number(line[5])
		if p.Key != line[0] || !single && (p.Speaker != "user" || rows[2*i+1].Speaker != "assistant") || lo < 0 || lo >= hi || hi > int64(len(p.Text)) || !utf8.ValidString(p.Text[lo:hi]) {
			t.Fatal("bad span", p.Key)
		}
		topic := line[1]
		if prior != nil {
			topic = prior[i].Claim.Entity
		}
		groups := []string{"activity/" + topic, "intent/" + line[2]}
		if line[3] != "-" {
			groups = append(groups, "day/"+line[3])
		}
		for _, group := range groups {
			kind, _, _ := strings.Cut(group, "/")
			marks = append(marks, mark{ID: kind + "-" + p.Key, Entity: group, Source: p.Key, Event: "exchange-" + p.Key, Role: line[2], Precision: "unknown", Anchor: p.Text[lo:hi]})
		}
	}
	rs, e := bind(rows, marks)
	must(e)
	return rs
}

func adjacency(key string) string {
	kind, _, _ := strings.Cut(key, "/")
	return map[string]string{"activity": "SHARES_TOPIC", "intent": "SHARES_INTENT", "day": "SHARES_DAY"}[kind]
}

// Requested keys are only candidates. A missing key contributes nothing.
const findKeys = "MATCH (a:Topic) WHERE a.key IN $keys RETURN a.key AS topic ORDER BY topic"

func (g *graph) axis(keys []any, kind string) ([]any, int) {
	if len(keys) == 0 {
		return nil, 0
	}
	var out []any
	n := 0
	stmt := findKeys
	if kind == "activity/" {
		stmt = scopes
	}
	for _, hit := range g.run(stmt, props{"keys": keys}) {
		key := hit[0].(string)
		if !strings.HasPrefix(key, kind) {
			continue
		}
		n++
		for _, r := range read(g.open(key, 999), g.ctx) {
			if r.Claim.Entity != key {
				panic("crossed stream")
			}
			out = add(out, r.Claim.Source)
		}
	}
	return out, n
}

func prefixed(kind string, names []string) []any {
	var keys []any
	for _, k := range names {
		keys = add(keys, kind+k)
	}
	return keys
}

func ranked(hits [][]any) []any {
	var keys []any
	for _, hit := range hits {
		keys = add(keys, hit[0])
	}
	return keys
}

func roundRobin(seed []any, lists [][]any, n int) []any {
	out := slices.Clone(seed)
	if n < len(out) {
		panic("seed loss")
	}
	for i := 0; len(out) < n; i++ {
		available := false
		for _, list := range lists {
			if i < len(list) {
				available = true
				out = add(out, list[i])
				if len(out) == n {
					break
				}
			}
		}
		if !available {
			panic("insufficient results")
		}
	}
	return out
}

// Do not count two matches on the same axis as independent support.
func intersect(seed []any, axes [4][]any) []any {
	out := slices.Clone(seed)
	votes := map[any]int{}
	for _, axis := range axes {
		seen := map[any]bool{}
		for _, k := range axis {
			if seen[k] {
				continue
			}
			seen[k] = true
			votes[k]++
			if votes[k] >= 2 {
				out = add(out, k)
			}
		}
	}
	return out
}

func TestDialVotes(t *testing.T) {
	axes := [4][]any{{"a", "b", "b"}, {"a", "c"}, {"d"}, {"d"}}
	if !slices.Equal(intersect([]any{"z"}, axes), []any{"z", "a", "d"}) {
		t.Fatal("votes or seed protection")
	}
	if !slices.Equal(intersect([]any{"c"}, axes), []any{"c", "a", "d"}) {
		t.Fatal("instruction protection")
	}
	if !slices.Equal(roundRobin([]any{"z"}, [][]any{{"z", "a", "c"}, {"a", "b", "d"}}, 3), []any{"z", "a", "b"}) {
		t.Fatal("matched budget")
	}
}

func (g *graph) runDials(q dialQuery, fetch func([]any) []string) dialRead {
	return g.dialsWithSize(q, fetch, 2)
}

func (g *graph) dialsWithSize(q dialQuery, fetch func([]any) []string, stride int) dialRead {
	res := dialRead{Bodies: map[string][]string{}}
	seeds := g.retrieve(q.Question, "", 6)
	if len(seeds) != 6 {
		panic("missing seeds")
	}
	flat := ranked(seeds)
	full := slices.Clone(flat)
	for _, part := range q.Parts {
		for _, k := range ranked(g.retrieve(part, "", 2)) {
			full = add(full, k)
		}
	}
	guided := []any{}
	for _, s := range seeds[:2] {
		hits := g.retrieve(q.Question, s[1].(string), 6)
		res.Walks++
		if len(hits) == 0 {
			res.Empty++
		}
		for _, hit := range hits {
			guided = add(guided, hit[0])
		}
	}
	old, _ := g.axis(flat, "activity/")
	for _, k := range guided {
		if !slices.Contains(old, k) {
			panic("cross-activity walk")
		}
	}
	var axes [4][]any
	axes[0], res.TopicScopes = g.axis(full, "activity/")
	axes[1], res.IntentScopes = g.axis(prefixed("intent/", q.Intents), "intent/")
	axes[2], res.DayScopes = g.axis(prefixed("day/", q.Days), "day/")
	axes[3] = guided
	res.AbsentKeys = len(q.Intents) + len(q.Days) - res.IntentScopes - res.DayScopes
	// Standing instructions receive explicit protection only for that key.
	protected := slices.Clone(full)
	if slices.Contains(q.Intents, "instruction") {
		instructions, _ := g.axis([]any{"intent/instruction"}, "intent/")
		for _, k := range instructions {
			protected = add(protected, k)
		}
	}
	primary := intersect(protected, axes)
	res.Bodies["six"] = fetch(flat)
	res.Bodies["topic"] = fetch(old)
	res.Bodies["split"] = fetch(full)
	res.Bodies["primary"] = fetch(primary)
	for i, k := range []string{"noTopic", "noIntent", "noDay", "noGuidance"} {
		dropped := axes
		dropped[i] = nil
		keep := protected
		if i == 1 {
			keep = full
		}
		res.Bodies[k] = fetch(intersect(keep, dropped))
	}
	res.Bodies["equal"], res.Bodies["splitEqual"] = g.volumeControls(q, full, len(primary), fetch)
	for _, arm := range []string{"primary", "equal", "splitEqual"} {
		if len(res.Bodies[arm]) != stride*len(primary) {
			panic("volume mismatch")
		}
	}
	return res
}
func (g *graph) volumeControls(q dialQuery, full []any, n int, fetch func([]any) []string) ([]string, []string) {
	whole := ranked(g.retrieve(q.Question, "", int64(n)))
	lists := [][]any{whole}
	for _, part := range q.Parts {
		lists = append(lists, ranked(g.retrieve(part, "", int64(n))))
	}
	return fetch(whole), fetch(roundRobin(full, lists, n))
}

func TestDualSearch(t *testing.T) {
	dir := os.Getenv("STORY_DIR")
	if dir == "" || os.Getenv("DUAL_RUN") != "1" {
		t.Skip("requires frozen maps and vector inputs")
	}
	for _, suffix := range []string{"01", "02", "05"} {
		name := "100K-" + suffix
		rows := sources(dir, name)
		var qs []dialQuery
		load(dir, name+".dials", &qs)
		for _, who := range []string{"A", "B"} {
			panel := who + suffix
			t.Run(panel, func(t *testing.T) {
				rs := facets(t, panel, rows)
				g := buildStreams(t, dir, name, rows, rs, adjacency)
				expected := map[string][]string{}
				for _, r := range rs {
					expected[r.Claim.Entity] = append(expected[r.Claim.Entity], r.Claim.ID)
				}
				for k, claims := range expected {
					if !slices.Equal(ids(read(g.open(k, 999), g.ctx)), claims) {
						t.Fatal("stream mismatch", k)
					}
				}
				fetch := g.delivery(t, rows)
				var captured []dialRead
				for _, q := range qs {
					captured = append(captured, g.runDials(q, fetch))
				}
				save(dir, panel+".reads", captured)
				must(os.Rename(filepath.Join(dir, name+".trace"), filepath.Join(dir, panel+".trace")))
				t.Log(len(rows)/2, "exchanges", len(expected), "streams", len(captured), "reads")
			})
		}
	}
}
