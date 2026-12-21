// Research-only reader over a single authorized snapshot.
package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type replay struct {
	Reports, Replies []report
	Pairs            [][2]string
	Reads            []question
	Fiction          bool
}

func follow(g graph, from, kind string) []string {
	rows, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(from), Direction: storage.AdjacentBoth, Types: []string{kind}})
	check(err)
	out := []string{}
	for _, r := range rows {
		n := r.StartNode
		if n == endpoint(from) {
			n = r.EndNode
		}
		id, ok := storage.ParseEdgeEndpointID(n)
		require(ok)
		out = append(out, string(id))
	}
	slices.Sort(out)
	return out
}

func loadReplay(g graph, in replay) (props, string, string, string) {
	stats := g.ingest(input{Reports: in.Reports}, func(_, _, _, _ string) string { return "insufficient" })
	kind, link, chain := "RESPONSE", "HAS_RESPONSE", "NEXT_RESPONSE"
	if in.Fiction {
		kind, link, chain = "REPORT", "CITED_BY", "NEXT"
	}
	last := ""
	for _, r := range in.Replies {
		n := storage.NodeID(r.ID)
		g.node(n, "Source", nil)
		g.add(edge(r.ID, n, n, kind, props{"content": r.Text}))
		if last != "" {
			g.link(last, r.ID, chain, nil)
		}
		last = r.ID
	}
	for _, p := range in.Pairs {
		g.link(p[0], p[1], link, nil)
	}
	return stats, kind, link, chain
}

func paths(in replay) props {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	stats, kind, link, chain := loadReplay(g, in)
	pairs := make([][2]string, 0, len(in.Pairs))
	for _, p := range in.Pairs {
		require(slices.Contains(follow(g, p[0], link), p[1]))
		pairs = append(pairs, p)
	}
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	run := func(text, start string) []string {
		opts := search.DefaultSearchOptions()
		opts.Relationships = true
		opts.Limit = 100
		opts.Types = []string{kind}
		if start != "" {
			v, err := search.ParseGuidedTraversal(props{"type": chain, "direction": "both", "startId": storage.RelationshipElementID("trial", storage.EdgeID(start)), "maxDepth": 3, "width": 32, "pool": 100}, 100)
			check(err)
			opts.Guided = v
		}
		result, err := svc.Search(ctx, text, nil, opts)
		check(err)
		ids := []string{}
		for _, h := range result.Results {
			require(h.Relationship != nil && h.Relationship.Type == kind)
			ids = append(ids, string(h.Relationship.ID))
		}
		return ids
	}
	reads := []props{}
	for _, q := range in.Reads {
		direct := []string{}
		for _, k := range q.Base {
			direct = unique(direct, follow(g, k, link))
		}
		seeds := direct[:min(2, len(direct))]
		if in.Fiction {
			seeds = q.Base
		}
		pool := run(q.Text, "")
		guided, window := []string{}, []string{}
		for _, k := range seeds {
			near := []string{k}
			frontier := near
			for range 3 {
				next := []string{}
				for _, src := range frontier {
					for _, dest := range follow(g, src, chain) {
						if !slices.Contains(near, dest) {
							next = append(next, dest)
						}
					}
				}
				window = unique(window, next)
				near = unique(near, next)
				frontier = next
			}
			hits := run(q.Text, k)
			for _, id := range hits {
				require(id != k && slices.Contains(pool, id) && slices.Contains(near, id))
			}
			guided = unique(guided, hits)
		}
		reads = append(reads, props{"pool": pool, "direct": direct, "guided": guided, "window": window, "starts": seeds})
	}
	return props{"stats": stats, "pairs": pairs, "reads": reads}
}

func TestReplies(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	x := replay{Reports: []report{{ID: "a", Text: "tulip"}, {ID: "b", Text: "pine"}}, Replies: []report{{ID: "c", Text: "orange"}, {ID: "d", Text: "purple"}}, Pairs: [][2]string{{"a", "c"}, {"b", "d"}}, Reads: []question{{Text: "purple", Base: []string{"a"}}, {Text: "pine", Base: []string{"a"}}, {Text: "purple"}}}
	rows := paths(x)["reads"].([]props)
	if !slices.Equal(rows[0]["direct"].([]string), []string{"c"}) || !slices.Equal(rows[0]["guided"].([]string), []string{"d"}) || len(rows[1]["guided"].([]string)) != 0 || len(rows[2]["guided"].([]string)) != 0 {
		t.Fatalf("unexpected routes %v", rows)
	}
}
func TestSnapshots(t *testing.T) {
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	root := os.Getenv("TRIAL_DIR")
	pathsIn, err := filepath.Glob(filepath.Join(root, "queries", "*.json"))
	check(err)
	require(len(pathsIn) == 154)
	for _, path := range pathsIn {
		b, err := os.ReadFile(path)
		check(err)
		var in replay
		check(json.Unmarshal(b, &in))
		buf, err := json.Marshal(paths(in))
		check(err)
		check(os.WriteFile(filepath.Join(root, "walks", filepath.Base(path)), buf, 0600))
		t.Log(filepath.Base(path))
	}
}
