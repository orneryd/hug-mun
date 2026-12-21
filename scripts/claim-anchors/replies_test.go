package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"sort"
	"testing"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type exchange struct{ User, Reply, Text string }
type querySet struct {
	Scope   string
	Answers []struct{ Single2 []string }
}
type replyChoice struct {
	Available, Matches       int
	Adjacent, Lexical, Fused []string
}

func reciprocal(lists ...[]string) []string {
	scores := map[string]float64{}
	var order []string
	for _, list := range lists {
		for i, k := range list {
			if _, ok := scores[k]; !ok {
				order = append(order, k)
			}
			scores[k] += 1 / float64(61+i)
		}
	}
	sort.SliceStable(order, func(i, j int) bool { return scores[order[i]] > scores[order[j]] })
	return order
}
func TestReciprocal(t *testing.T) {
	got := reciprocal([]string{"u", "x"}, []string{"a", "x"})
	if !slices.Equal(got, []string{"x", "u", "a"}) {
		t.Fatal(got)
	}
}
func readReplies(in input, pairs []exchange, sets querySet) []replyChoice {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	for j := range in.Reports {
		in.Reports[j].Fields = nil
	}
	g.ingest(in, nil)
	expected := map[string]string{}
	for _, p := range pairs {
		n := storage.NodeID(p.Reply)
		require(p.Text != "" && p.User[0] == 'u' && p.Reply[0] == 'a' && expected[p.User] == "")
		expected[p.User] = p.Reply
		g.node(n, "Response", nil)
		g.add(edge(p.Reply, n, n, "REPLY", props{"content": p.Text}))
		g.link(p.User, p.Reply, "NEXT_REPLY", props{"status": "adjacent"})
	}
	// Project each native edge once. There are no claim writes in this graph.
	reached := map[string]string{}
	for _, r := range in.Reports {
		edges, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(r.ID), Types: []string{"NEXT_REPLY"}, Direction: storage.AdjacentOutgoing})
		check(err)
		require(len(edges) <= 1)
		if len(edges) > 0 {
			id, ok := storage.ParseEdgeEndpointID(edges[0].EndNode)
			require(ok && expected[r.ID] == string(id))
			reached[r.ID] = string(id)
		}
	}
	require(len(expected) == len(reached))
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	var out []replyChoice
	for i, q := range in.Questions {
		var adj, lex []string
		for _, id := range sets.Answers[i].Single2 {
			if next := reached[id]; next != "" {
				adj = append(adj, next)
			}
		}
		opts := search.DefaultSearchOptions()
		opts.Relationships = true
		opts.Types = []string{"REPLY"}
		opts.Limit = 200
		resp, err := svc.Search(ctx, q.Text, nil, opts)
		check(err)
		for _, h := range resp.Results {
			require(h.Relationship.Type == "REPLY")
			lex = append(lex, string(h.Relationship.ID))
		}
		n := min(200, len(adj), len(lex))
		out = append(out, replyChoice{len(adj), len(lex), adj[:n], lex[:n], reciprocal(adj, lex)[:n]})
	}
	return out
}
func TestReplyLinks(t *testing.T) {
	dir := folder(t)
	sets := readLines[querySet](dir, "refill.jsonl")
	require(len(sets) == 100)
	out, err := os.OpenFile(filepath.Join(dir, "replies.jsonl"), os.O_EXCL|os.O_WRONLY|os.O_CREATE, 0600)
	check(err)
	defer out.Close()
	for _, s := range sets {
		var in input
		var rows []exchange
		readFixture(dir, filepath.Join("input", s.Scope+".json"), &in)
		readFixture(dir, filepath.Join("exchanges", s.Scope+".json"), &rows)
		require(s.Scope == in.Scope && len(in.Questions) == 20 && len(s.Answers) == 20)
		check(json.NewEncoder(out).Encode(props{"scope": s.Scope, "answers": readReplies(in, rows, s)}))
	}
}
