//go:build storykeys

package storykeys

import (
	"encoding/csv"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"

	"github.com/orneryd/nornicdb/pkg/storage"
)

const treeStudy = "../../notes/ai-generated/activity-tree"
const parentVotes = `MATCH (a:Topic)-[:REPORT]->(m:Passage)
MATCH (a)-[:PART_OF]->(p:Endeavor)
WHERE m.key IN $keys RETURN p.key AS parent, m.key AS source`
const childKeys = `MATCH (a:Topic)-[:PART_OF]->(p:Endeavor) WHERE p.key = $parent RETURN a.key AS activity ORDER BY activity`

const multiStudy = "../../notes/ai-generated/multi-parent"

func panels() []string {
	names := []string{"08", "13", "fiction19", "fiction26", "01", "02"}
	if os.Getenv("MULTI_RUN") == "1" {
		names = append(names, "07", "17")
	}
	if rankRun() {
		names = append(names, "06", "09")
	}
	return names
}

type treeRead struct {
	Votes           []string `json:",omitempty"` // one per aspect, empty on abstention
	Bodies          map[string][]string
	Selected        string
	Children, Empty int
}

func legacyMap(panel string) map[string]string {
	f, e := os.Open(filepath.Join(treeStudy, "legacy.tsv"))
	must(e)
	defer f.Close()
	reader := csv.NewReader(f)
	reader.Comma = '\t'
	reader.FieldsPerRecord = 3
	rows, e := reader.ReadAll()
	must(e)
	m := map[string]string{}
	for _, r := range rows {
		if r[0] == panel {
			if m["activity/"+r[1]] != "" {
				panic("duplicate parent proposal")
			}
			m["activity/"+r[1]] = r[2]
		}
	}
	return m
}

// An unbound activity has no upward edge. A parent label does not resolve any event.
func (g *graph) installParents(assign map[string]string) {
	created := map[string]bool{}
	var children []string
	for k := range g.streams {
		if strings.HasPrefix(k, "activity/") {
			children = append(children, k)
		}
	}
	slices.Sort(children)
	for _, k := range children {
		parent := assign[k]
		if parent == "" {
			panic("missing annotation")
		}
		if parent == "-" {
			continue
		}
		id := "parent/" + parent
		if !created[parent] {
			g.node(id, "Endeavor", props{"key": parent}, nil, nil)
			created[parent] = true
		}
		g.edge(&storage.Edge{ID: storage.EdgeID("up/" + k), Type: "PART_OF", StartNode: storage.NodeID("topic/" + k), EndNode: storage.NodeID(id)})
	}
}

func dominant(rows [][]any) string {
	counts := map[string]int{}
	owner := map[string]string{}
	for _, r := range rows {
		p, k := r[0].(string), r[1].(string)
		if prev, ok := owner[k]; ok {
			if prev != p {
				return ""
			}
			continue
		}
		counts[p]++
		owner[k] = p
	}
	best, n := "", 1
	for k, v := range counts {
		if v > n {
			best, n = k, v
		} else if v == n {
			best = ""
		}
	}
	return best
}

func TestTreeVotes(t *testing.T) {
	a, b, c := []any{"first", "u1"}, []any{"first", "u3"}, []any{"second", "u5"}
	if dominant([][]any{a, a}) != "" || dominant([][]any{a, b, c, {"second", "u7"}}) != "" ||
		dominant([][]any{a, b, {"other", "u3"}}) != "" || dominant([][]any{c, b, a, c}) != "first" {
		t.Fatal("invalid parent selection")
	}
}

func (g *graph) expandParent(parent string, base []any, parents map[string]string) ([]any, []any, int) {
	return g.collectParent(parent, base, parents, nil)
}

func (g *graph) collectParent(parent string, base []any, parents map[string]string, chains *[][]any) ([]any, []any, int) {
	edges, all := slices.Clone(base), slices.Clone(base)
	if parent == "" {
		return edges, all, 0
	}
	children := g.run(childKeys, props{"parent": parent})
	expected := map[string]bool{}
	for topic, p := range parents {
		if p == parent && g.streams[topic] != nil {
			expected[topic] = true
		}
	}
	for _, row := range children {
		topic := row[0].(string)
		if !expected[topic] {
			panic("child outside selected parent")
		}
		delete(expected, topic)
		rs := read(g.open(topic, 999), g.ctx)
		if len(rs) == 0 {
			panic("empty child")
		}
		var chain []any
		for i, r := range rs {
			if r.Claim.Entity != topic {
				panic("wrong child")
			}
			k := r.Claim.Source
			all = add(all, k)
			if chains != nil {
				chain = append(chain, k)
			}
			if i == 0 || i == len(rs)-1 {
				edges = add(edges, k)
			}
		}
		if chains != nil {
			*chains = append(*chains, chain)
		}
	}
	if len(expected) != 0 || len(children) == 0 {
		panic("missing child scope")
	}
	return edges, all, len(children)
}

func (g *graph) treeSearch(q dialQuery, rows []passage, fetch func([]any) []string, parents map[string]string) treeRead {
	stride := 2
	if rows[0].Scope == "fiction" {
		stride = 1
	}
	d := g.dialsWithSize(q, fetch, stride)
	// Keep replies attached without counting them as independent votes.
	visible := map[string]bool{}
	for _, r := range rows {
		if r.Speaker != "assistant" {
			visible[r.Key] = true
		}
	}
	keys := func(ids []string) []any {
		var ks []any
		for _, k := range ids {
			if visible[k] {
				ks = add(ks, k)
			}
		}
		return ks
	}
	seeds := keys(d.Bodies["split"])
	p := g.pick(seeds)
	var chains [][]any
	var capture *[][]any
	if rankRun() {
		capture = &chains
	}
	boundary, all, n := g.collectParent(p, keys(d.Bodies["primary"]), parents, capture)
	result := treeRead{Selected: p, Children: n, Empty: d.Empty, Bodies: map[string][]string{
		"six": d.Bodies["six"], "dials": d.Bodies["primary"], "tree": fetch(boundary), "all": fetch(all),
	}}
	result.Bodies["equal"], result.Bodies["splitEqual"] = g.volumeControls(q, seeds, len(boundary), fetch)
	for _, arm := range []string{"tree", "equal", "splitEqual"} {
		if len(result.Bodies[arm]) != stride*len(boundary) {
			panic("different volume")
		}
	}
	if os.Getenv("MULTI_RUN") == "1" {
		g.extend(&result, q, parents, seeds, boundary, all, fetch, stride, capture)
		if rankRun() {
			g.rankChains(&result, q, chains, keys(result.Bodies["splitMatched"]), keys(result.Bodies["dials"]), len(visible), stride, fetch)
		}
	}
	return result
}

// Two identically named activities live in one graph and share the same
// writing vocabulary. Only the chosen parent's timeline may be added.
func TestTreeNamesakes(t *testing.T) {
	dir := t.TempDir()
	var rows []passage
	var marks []mark
	vectors := map[string][]float32{}
	parents := map[string]string{}
	for i, p := range []string{"one", "two", "one", "two", "one", "two"} {
		key := "r" + string(rune('a'+i))
		text := "release " + key
		digest := hash([]byte(text))
		v := make([]float32, 1024)
		v[i] = 1
		vectors[digest] = v
		rows = append(rows, passage{Key: key, Speaker: "report", Text: text, Tick: int64(i + 1), SHA256: digest})
		k := "activity/" + p + "/release"
		parents[k] = p
		marks = append(marks, mark{ID: "claim-" + key, Source: key, Entity: k, Event: key, Role: "report", Precision: "unknown", Anchor: text})
	}
	save(dir, "vectors.json", vectors)
	rs, e := bind(rows, marks)
	must(e)
	g := buildStreams(t, dir, "namesakes", rows, rs, adjacency)
	g.installParents(parents)
	votes := g.run(parentVotes, props{"keys": []any{"ra", "rc", "rb"}})
	p := dominant(votes)
	edge, all, n := g.expandParent(p, nil, parents)
	if p != "one" || n != 1 || !slices.Equal(edge, []any{"ra", "re"}) || !slices.Equal(all, []any{"ra", "rc", "re"}) {
		t.Fatal(votes, p, edge, all)
	}
}

func treeInputs(t *testing.T, dir, panel string) ([]passage, []report, map[string]string) {
	suffix := panel[1:]
	if suffix == "01" || suffix == "02" {
		rows := sources(dir, "100K-"+suffix)
		return rows, facets(t, panel, rows), legacyMap(panel)
	}
	fiction := strings.HasPrefix(suffix, "fiction")
	name := "100K-" + suffix
	if fiction {
		name = "fiction"
		panel = panel[:1] + name
	}
	rows := sources(dir, name)
	study := treeStudy
	if suffix == "07" || suffix == "17" {
		study = multiStudy
	}
	if suffix == "06" || suffix == "09" {
		study = rankStudy
	}
	rs := readFacets(t, study, panel, rows, nil, fiction)
	if suffix == "fiction19" {
		rows = slices.DeleteFunc(rows, func(p passage) bool { return p.Tick > 19 })
		rs = slices.DeleteFunc(rs, func(r report) bool { return r.Passage.Tick > 19 })
		if len(rows) != 13 {
			t.Fatal("wrong receipt boundary")
		}
	}
	parents := map[string]string{}
	for _, r := range rs {
		k := r.Claim.Entity
		if rest, ok := strings.CutPrefix(k, "activity/"); ok {
			p, child, found := strings.Cut(rest, "/")
			if !found || child == "" || p == "" {
				t.Fatal("unscoped activity")
			}
			parents[k] = p
		}
	}
	return rows, rs, parents
}

func TestTreeSearch(t *testing.T) {
	dir := os.Getenv("STORY_DIR")
	if dir == "" || os.Getenv("TREE_RUN") != "1" {
		t.Skip("requires frozen inputs")
	}
	for _, suffix := range panels() {
		name := "100K-" + suffix
		if strings.HasPrefix(suffix, "fiction") {
			name = "fiction"
		}
		var queries []dialQuery
		load(dir, name+".dials", &queries)
		for _, who := range []string{"A", "B"} {
			panel := who + suffix
			t.Run(panel, func(t *testing.T) {
				rows, rs, parents := treeInputs(t, dir, panel)
				g := buildStreams(t, dir, name, rows, rs, adjacency)
				g.installParents(parents)
				// Check each source's actual graph binding, independently of retrieval ranks.
				owner := map[string]string{}
				var visible []any
				for _, r := range rs {
					if p := parents[r.Claim.Entity]; p != "" {
						visible = append(visible, r.Claim.Source)
						if p != "-" {
							owner[r.Claim.Source] = p
						}
					}
				}
				for _, pair := range g.run(parentVotes, props{"keys": visible}) {
					k := pair[1].(string)
					if owner[k] != pair[0] {
						t.Fatal("misbound source", k)
					}
					delete(owner, k)
				}
				if len(owner) > 0 {
					t.Fatal("unlinked source")
				}
				var results []treeRead
				fetch := g.delivery(t, rows)
				for _, q := range queries {
					results = append(results, g.treeSearch(q, rows, fetch, parents))
				}
				save(dir, panel+".tree", results)
				must(os.Rename(filepath.Join(dir, name+".trace"), filepath.Join(dir, panel+".trace")))
				t.Log(len(rows), "messages", len(parents), "activities", len(queries), "queries")
			})
		}
	}
}
